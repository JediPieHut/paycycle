"""Where the database lives, and the CLI entry points that pick it."""
import os
import sqlite3
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
from threading import Barrier

import pytest

from paycycle import cli, db


def _clear(monkeypatch):
    for v in ("PAYCYCLE_DB", "XDG_DATA_HOME"):
        monkeypatch.delenv(v, raising=False)


def test_default_is_xdg_data_home(monkeypatch, tmp_path):
    _clear(monkeypatch)
    monkeypatch.setenv("HOME", str(tmp_path))
    assert db.default_path() == tmp_path / ".local/share/paycycle/paycycle.db"
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))
    assert db.default_path() == tmp_path / "data/paycycle/paycycle.db"
    monkeypatch.setenv("XDG_DATA_HOME", "relative/ignored")          # the XDG spec says relative paths are invalid
    assert db.default_path() == tmp_path / ".local/share/paycycle/paycycle.db"


def test_env_override_wins(monkeypatch, tmp_path):
    _clear(monkeypatch)
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))
    monkeypatch.setenv("PAYCYCLE_DB", str(tmp_path / "new.db"))
    assert db.default_path() == tmp_path / "new.db"


def test_connect_creates_a_private_folder_but_leaves_existing_ones_alone(tmp_path):
    p = tmp_path / "fresh" / "nested" / "paycycle.db"
    db.connect(p).close()
    assert (p.parent.stat().st_mode & 0o777) == 0o700 and (p.stat().st_mode & 0o777) == 0o600
    shared = tmp_path / "shared"
    shared.mkdir(mode=0o755)
    db.connect(shared / "b.db").close()
    assert (shared.stat().st_mode & 0o777) == 0o755


@pytest.mark.skipif(os.name != "posix", reason="POSIX permissions")
def test_new_database_and_sidecars_are_private_during_first_connection(tmp_path):
    shared = tmp_path / "shared"
    shared.mkdir()
    shared.chmod(0o755)
    script = """
import stat
import sys
from contextlib import closing
from pathlib import Path
from paycycle import db

p = Path(sys.argv[1])
with closing(db.connect(p)) as conn:
    assert conn.execute('PRAGMA journal_mode').fetchone()[0] == 'wal'
    modes = {f.name: oct(stat.S_IMODE(f.stat().st_mode)) for f in p.parent.iterdir()}
    assert modes == {p.name + suffix: '0o600' for suffix in ('', '-wal', '-shm')}, modes
    assert stat.S_IMODE(p.parent.stat().st_mode) == 0o755
    probe = p.with_name('umask-probe')
    probe.touch()
    assert stat.S_IMODE(probe.stat().st_mode) == 0o644
"""
    result = subprocess.run([sys.executable, "-c", script, str(shared / "fresh.db")],
                            capture_output=True, text=True, umask=0o022, timeout=15)
    assert result.returncode == 0, result.stderr


def test_connect_memory_does_not_create_a_file(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    with closing(db.connect(":memory:")) as conn:
        assert db.get_meta(conn, "cycle_start_day") == "10"
    assert not list(tmp_path.iterdir())


def test_concurrent_first_connections_share_one_database(tmp_path):
    p = tmp_path / "new-parent" / "fresh.db"
    start = Barrier(8, timeout=10)

    def connect_and_write(i):
        start.wait()
        with closing(db.connect(p)) as conn:
            db.set_meta(conn, f"worker_{i}", str(i))

    with ThreadPoolExecutor(8) as pool:
        list(pool.map(connect_and_write, range(8)))
    with closing(db.connect(p)) as conn:
        assert [db.get_meta(conn, f"worker_{i}") for i in range(8)] == list(map(str, range(8)))


def test_connect_leaves_invalid_existing_file_intact(tmp_path):
    p = tmp_path / "invalid.db"
    original = b"not a SQLite database"
    p.write_bytes(original)
    with pytest.raises(sqlite3.DatabaseError, match="not a database"):
        db.connect(p)
    assert p.read_bytes() == original


def test_failed_initialization_closes_connection_and_allows_retry(tmp_path, monkeypatch):
    p = tmp_path / "fixture.db"
    real_connect = sqlite3.connect
    opened = []

    class InterruptedInit(sqlite3.Connection):
        def executescript(self, sql):
            raise sqlite3.OperationalError("simulated initialization error")

    def open_fixture(path, **kwargs):
        c = real_connect(path, factory=InterruptedInit, **kwargs)
        opened.append(c)
        return c

    with monkeypatch.context() as patch:
        patch.setattr(sqlite3, "connect", open_fixture)
        with pytest.raises(sqlite3.OperationalError, match="simulated initialization error"):
            db.connect(p)
    assert len(opened) == 1
    with pytest.raises(sqlite3.ProgrammingError, match="closed"):
        opened[0].execute("SELECT 1")
    with closing(db.connect(p)) as conn:
        assert db.get_meta(conn, "cycle_start_day") == "10"


@pytest.mark.skipif(os.name != "posix", reason="POSIX symlinks")
def test_connect_does_not_create_a_database_through_a_dangling_symlink(tmp_path):
    p = tmp_path / "link.db"
    target = tmp_path / "missing.db"
    p.symlink_to(target)
    with pytest.raises(OSError):
        db.connect(p)
    assert p.is_symlink() and not target.exists()


def test_cli_db_flag(monkeypatch, tmp_path, capsys):
    _clear(monkeypatch)
    monkeypatch.setenv("PAYCYCLE_DB", str(tmp_path / "unused.db"))     # restored after the test
    target = tmp_path / "flag.db"
    assert cli.main(["--db", str(target), "goals"]) == 0
    assert target.exists() and not (tmp_path / "unused.db").exists()
    assert capsys.readouterr().out.strip() == "No goals yet."


def test_serve_help_explains_database_selection(capsys):
    with pytest.raises(SystemExit) as result:
        cli.main(["serve", "--help"])
    assert result.value.code == 0
    help_text = " ".join(capsys.readouterr().out.split())
    assert "overrides $PAYCYCLE_DB" in help_text
    assert "$XDG_DATA_HOME/paycycle/paycycle.db" in help_text
    assert "~/.local/share/paycycle/paycycle.db" in help_text


def test_serve_passes_host_and_port_to_uvicorn(monkeypatch, tmp_path, capsys):
    import uvicorn
    monkeypatch.setenv("PAYCYCLE_DB", str(tmp_path / "s.db"))
    seen = {}
    monkeypatch.setattr(uvicorn, "run", lambda app, **kw: seen.update(kw, app=app))
    assert cli.main(["serve", "--port", "8799"]) == 0
    assert seen["host"] == "127.0.0.1" and seen["port"] == 8799
    assert "warning" not in capsys.readouterr().err
    assert cli.main(["serve", "--host", "0.0.0.0"]) == 0
    assert seen["port"] == 8780 and "no login" in capsys.readouterr().err


def test_python_dash_m_runs(tmp_path):
    env = {k: v for k, v in os.environ.items() if k not in ("PYTHONPATH", "PYTHONHOME")}
    env["PAYCYCLE_DB"] = str(tmp_path / "m.db")
    root = Path(__file__).resolve().parents[1]
    r = subprocess.run([sys.executable, "-m", "paycycle", "--help"], cwd=root, env=env, capture_output=True, text=True)
    assert r.returncode == 0 and "paycycle" in r.stdout and "serve" in r.stdout and "demo" in r.stdout
