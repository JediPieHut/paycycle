import os
import sqlite3
import stat
from contextlib import closing
from datetime import datetime
from pathlib import Path

import pytest

from paycycle import db


def test_schema_created_and_idempotent(tmp_path):
    p = tmp_path / "b.db"
    c = db.connect(p); c.close()
    c = db.connect(p)
    names = {r[0] for r in c.execute("select name from sqlite_master where type='table'")}
    assert {"meta", "groups", "categories", "transactions", "rules", "plan", "plan_income", "recurring", "imports"} <= names
    assert db.get_meta(c, "cycle_start_day") == "10"
    assert db.get_meta(c, "counted_products") == "Current"


def test_backup_keeps_last_20(tmp_path):
    p = tmp_path / "b.db"
    c = db.connect(p)
    for _ in range(23):
        db.backup(c, p)
    assert len(list((tmp_path / "backups").glob("budget-*.db"))) == 20


@pytest.mark.parametrize("keep", [0, -1])
def test_backup_rejects_nonpositive_retention_without_creating_a_snapshot(conn, tmp_path, keep):
    with pytest.raises(ValueError, match="positive"):
        db.backup(conn, keep=keep)
    assert not (tmp_path / "backups").exists()


@pytest.mark.skipif(os.name != "posix", reason="POSIX permissions")
@pytest.mark.parametrize("mask", [0o022, 0o000])
def test_backup_starts_private(tmp_path, monkeypatch, mask):
    connect = sqlite3.connect
    observed = []

    def observe_destination(path):
        out = Path(path)
        observed.append(out)
        assert stat.S_IMODE(out.parent.stat().st_mode) == 0o700
        assert stat.S_IMODE(out.stat().st_mode) == 0o600
        return connect(path)

    with closing(db.connect(tmp_path / "fixture.db")) as conn:
        db.set_meta(conn, "marker", "fictional")
        monkeypatch.setattr(sqlite3, "connect", observe_destination)
        previous = os.umask(mask)
        try:
            out = db.backup(conn)
        finally:
            os.umask(previous)
    assert observed == [out]
    assert stat.S_IMODE(out.stat().st_mode) == 0o600
    with closing(connect(out)) as snapshot:
        assert db.get_meta(snapshot, "marker") == "fictional"


def test_backup_does_not_replace_a_name_collision(tmp_path, monkeypatch):
    class FrozenClock:
        @staticmethod
        def now():
            return datetime(2030, 1, 2, 3, 4, 5, 6)

    monkeypatch.setattr(db, "datetime", FrozenClock)
    with closing(sqlite3.connect(":memory:")) as conn:
        conn.execute("CREATE TABLE fixture (value TEXT)")
        conn.execute("INSERT INTO fixture VALUES ('first')")
        conn.commit()
        out = db.backup(conn, tmp_path / "fixture.db")
        before = out.read_bytes()
        conn.execute("UPDATE fixture SET value = 'second'")
        conn.commit()
        with pytest.raises(FileExistsError):
            db.backup(conn, tmp_path / "fixture.db")
    assert out.read_bytes() == before
    assert list(out.parent.iterdir()) == [out]


@pytest.mark.parametrize("stage", ["open", "copy"])
def test_failed_backup_removes_partial_output(tmp_path, monkeypatch, stage):
    class InterruptedCopy(sqlite3.Connection):
        destination = None

        def backup(self, target, *, pages=-1, progress=None, name="main", sleep=0.250):
            self.destination = target
            target.execute("BEGIN")
            target.execute("CREATE TABLE incomplete (value TEXT)")
            raise sqlite3.OperationalError("simulated backup error")

    def fail_open(path):
        raise sqlite3.OperationalError("simulated backup error")

    with closing(sqlite3.connect(":memory:", factory=InterruptedCopy)) as conn:
        if stage == "open":
            monkeypatch.setattr(sqlite3, "connect", fail_open)
        with pytest.raises(sqlite3.OperationalError, match="simulated backup error"):
            db.backup(conn, tmp_path / "fixture.db")
        if conn.destination is not None:
            with pytest.raises(sqlite3.ProgrammingError, match="closed"):
                conn.destination.execute("SELECT 1")
    assert not list((tmp_path / "backups").iterdir())


@pytest.mark.skipif(os.name != "posix", reason="POSIX permissions")
def test_backup_leaves_existing_directory_and_unmanaged_archive_alone(tmp_path):
    backups = tmp_path / "backups"
    backups.mkdir()
    backups.chmod(0o755)
    manual = backups / "budget-manual.db"
    manual.write_bytes(b"manual archive")
    manual.chmod(0o640)
    link = backups / "budget-20000101-000000-000000.db"
    link.symlink_to(manual)
    old = backups / "budget-20000101-000000-000001.db"
    old.touch()
    with closing(db.connect(tmp_path / "fixture.db")) as conn:
        out = db.backup(conn, keep=1)
    assert stat.S_IMODE(backups.stat().st_mode) == 0o755
    assert stat.S_IMODE(out.stat().st_mode) == 0o600
    assert manual.read_bytes() == b"manual archive"
    assert stat.S_IMODE(manual.stat().st_mode) == 0o640
    assert link.is_symlink() and link.readlink() == manual
    assert set(backups.iterdir()) == {out, manual, link}


def test_backup_uses_connected_database_not_environment(tmp_path, monkeypatch):
    source = tmp_path / "connected" / "working.db"
    wrong = tmp_path / "configured" / "wrong.db"
    with closing(db.connect(wrong)) as other, closing(db.connect(source)) as conn:
        db.set_meta(other, "marker", "wrong data")
        db.set_meta(conn, "marker", "snapshot data")
        monkeypatch.setenv("PAYCYCLE_DB", str(wrong))
        out = db.backup(conn)
    assert out.parent == source.parent / "backups"
    assert not (wrong.parent / "backups").exists()
    with closing(sqlite3.connect(out)) as snapshot:
        assert db.get_meta(snapshot, "marker") == "snapshot data"


def test_backup_explicit_path_controls_destination_only(tmp_path):
    with closing(sqlite3.connect(":memory:")) as conn:
        conn.execute("CREATE TABLE fixture (value TEXT)")
        conn.execute("INSERT INTO fixture VALUES ('snapshot data')")
        conn.commit()
        out = db.backup(conn, str(tmp_path / "chosen.db"))
    assert out.parent == tmp_path / "backups"
    assert not (tmp_path / "chosen.db").exists()
    with closing(sqlite3.connect(out)) as snapshot:
        assert snapshot.execute("SELECT value FROM fixture").fetchone()[0] == "snapshot data"


def test_backup_in_memory_requires_explicit_path(tmp_path, monkeypatch):
    monkeypatch.setenv("PAYCYCLE_DB", str(tmp_path / "unrelated.db"))
    with closing(sqlite3.connect(":memory:")) as conn:
        conn.execute("ATTACH DATABASE ? AS attached", (str(tmp_path / "attached.db"),))
        with pytest.raises(ValueError, match="explicit.*path"):
            db.backup(conn)
    assert not (tmp_path / "backups").exists()


def test_goals_table_and_rollover_column_added_to_old_db(tmp_path):
    p = tmp_path / "old.db"
    old = sqlite3.connect(p)
    old.executescript(db.SCHEMA.split("CREATE TABLE IF NOT EXISTS goals")[0])   # first-version schema, no goals
    old.execute("INSERT INTO categories(name) VALUES ('Groceries')")
    old.commit(); old.close()
    assert "rollover" not in {r[1] for r in sqlite3.connect(p).execute("PRAGMA table_info(categories)")}
    c = db.connect(p)
    assert "rollover" in {r["name"] for r in c.execute("PRAGMA table_info(categories)")}
    assert c.execute("SELECT rollover FROM categories").fetchone()[0] == 0
    assert c.execute("SELECT count(*) FROM sqlite_master WHERE name='goals'").fetchone()[0] == 1
    c.close()
    db.connect(p).close()                                                        # idempotent
