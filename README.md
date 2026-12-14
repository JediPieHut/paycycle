# Paycycle

A local budgeting app where the month runs from payday to payday.

[Try the fictional budget in your browser](https://jedipiehut.com/#paycycle) · [Install and run the demo](#quick-start) · [Ask your agent](#ask-your-agent) · [Release checks](docs/release.md)

![Paycycle overview: budget left before payday, spending against last cycle, and where the money went](docs/screenshots/overview-desktop.png)

Finance apps are busy and bloated, and the ready-made Hermes finance dashboard I installed was not built around Revolut and German banks. My month starts on payday, because I am paid on the 10th. I built my own with Fable and Opus in Hermes, and it is quite a simple maths problem, basically. It lives as a tab in my own dashboard.

## What it does

- **Payday to payday.** Every total, chart and budget runs from your payday to the day before the next one. The start day is a setting from 1 to 28.
- **Budget left before payday.** What is left in your budgets this cycle, minus bills still due that no budget covers, with an amount per day until payday.
- **Learning categories.** File a payment once and Paycycle remembers the merchant. Later imports file it for you.
- **Cycle comparison.** Spending so far against the same day of the last cycle, as a running total and day by day.
- **Revolut CSV import, kept on your computer.** Your budget sits in one SQLite file. Paycycle never asks for your bank login and the page loads nothing from other servers.

**What I would change:** it only reads Revolut CSV statements for now. Any other bank needs its own parser first ([how to add one](docs/importing.md)).

<details>
<summary>More features, and how the Overview totals fit together</summary>

| | |
|---|---|
| **Review queue** | Paycycle groups uncategorised payments by merchant so you can file them together. |
| **Your own rules** | Add rules for exact merchant, starts with, or contains. |
| **Budget builder** | Groups, categories with colours, emoji or a logo, and a budget per category. A budget carries forward to later cycles until you change it. |
| **Rollover** | Turn it on for a category and what you did not spend carries into the next cycle. Overspending carries too, as a negative amount. |
| **Splits** | Spread one payment across several categories, such as a housemate paying back rent and shopping. The next payment from the same merchant with the same amount is split the same way. |
| **Recurring payments** | Paycycle suggests payments that repeat weekly, fortnightly, monthly, quarterly or yearly. Confirm the ones you expect to recur so they count as bills due. |
| **Goals** | Track savings by an account's balance (such as a savings pocket), by a savings category, or by hand. With a target date you see what you need to put aside each cycle. |
| **Weekly digest** | A short plain-text summary for a chat message or email. |
| **Command line** | Import, file, list and summarise from the terminal, with JSON output for scripts. |
| **Phone layout** | The same screens work at phone width. |

### How the Overview totals fit together

**Total spent** includes spending both in and outside budgets. Spending outside budgets includes uncategorised outflows and spending in expense categories without a budget or rollover. It appears in the spending charts but does not reduce what is left in your budgets.

**Budget left before payday** starts with the planned amounts plus any positive or negative rollover, then subtracts spending in those budgeted categories and confirmed bills still due outside budgets. Bills filed in a budgeted category are not subtracted again. This is a budget figure, not your bank balance.

</details>

## Ask your agent

In my setup, Paycycle plugs into my agent so I can sort transactions and ask questions in chat. The skill in this repo is the read-only part. It lets Hermes Agent or OpenClaw read the cycle summary, categories and goals, and it changes nothing.

Here is a real reply from Hermes Agent (GPT-6.3 Astra) on the fictional demo budget, recorded on 14 December 2026. All the figures are demo data.

> **Question:** How much is left before payday?
>
> **Reply:** You have €873.73 left in your budget before payday — about €32.36 per day for the remaining 27 days.
>
> Current cycle: 10 Dec 2026 – 9 Jan 2027
>
> Available budget: €1,506.04<br>
> Budgeted spending: €632.31<br>
> Remaining budget: €873.73
>
> All upcoming bills fall within budgeted categories.
>
> This is your demo budget, not a bank balance. Data is current through 13 December.

The agent got its numbers from the skill, which ran `read.py summary` and returned:

```text
10 Dec 2026 – 9 Jan 2027 · day 4 of 31 (data up to 2026-12-13)
Total spent €655.71 · last cycle at this point €525.94 · full last cycle €1,345.20
€632.31 spent in budgeted categories · €23.40 spent outside budgets (including uncategorised spending)
€1,506.04 available (€1,438 planned, €68.04 rollover) · €873.73 left in budgets
€1,110.39 in bills still due, €0 outside budgets · €873.73 left after bills outside budgets (€32.36/day for 27 days). This is not a bank balance.
Income €1,980 (planned €1,980) · moved to savings €450
2 payments need a category (budget review)
```

Setup, and what reaches the model provider, is in [INSTALL.md](INSTALL.md).

## Screenshots

| | |
|---|---|
| ![Overview on a phone](docs/screenshots/overview-phone.png) | ![Review queue with category suggestions](docs/screenshots/review.png) |
| Overview on a phone | Review: file new merchants once |
| ![Budget builder with groups, categories and rollover](docs/screenshots/categories.png) | ![Transactions with a split payment opened](docs/screenshots/transactions-split.png) |
| Categories and budgets, with rollover | Transactions, with a split payment |
| ![Savings goals](docs/screenshots/goals.png) | ![Recurring payments, suggested and tracked](docs/screenshots/recurring.png) |
| Goals | Recurring payments |

All screenshots use the built-in demo data. The merchants and amounts are made up. The [demo Import screen](docs/screenshots/import-demo.png) does not accept statements.

For a short tour, open [docs/presentation.html](docs/presentation.html) in a browser and use the arrow keys.

## Quick start

Use Python 3.11 or newer with `venv` and `pip` available. On Linux or macOS:

```sh
git clone https://github.com/JediPieHut/paycycle.git
cd paycycle
sh scripts/install.sh .venv
.venv/bin/paycycle serve-demo
```

If you already have a source checkout or extracted source archive, start with `sh scripts/install.sh .venv` from its root.

The installer creates a new virtual environment and downloads Python dependencies. It does not initialize a budget or install an agent skill. If `.venv` already exists, choose another unused directory.

Open <http://127.0.0.1:8781>. In Overview, find **Budget left before payday**, then open Review or Goals to explore the fictional budget. If port 8781 is in use, pass `--port 8782` and open that port instead.

The demo blocks statement imports and ignores your normal database settings. Stop it with Ctrl+C to discard the temporary budget. Run `serve-demo` again for a fresh demo.

On Windows, run `py -3 --version` in PowerShell. Continue only if it reports Python 3.11 or newer. From the source folder, use an unused virtual environment path:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install .
.\.venv\Scripts\paycycle.exe serve-demo
```

### Install a release wheel

Download the wheel and `SHA256SUMS` from the same [GitHub release](https://github.com/JediPieHut/paycycle/releases). From the download directory on Linux or macOS, check the download:

```sh
shasum -a 256 -c --ignore-missing SHA256SUMS
```

Continue only if the check succeeds and reports `paycycle-0.2.0-py3-none-any.whl: OK`.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install ./paycycle-0.2.0-py3-none-any.whl
.venv/bin/paycycle serve-demo
```

Use an unused virtual environment path. The default install fetches dependencies from your Python package index. The wheel contains the app and CLI. Use the source archive or a checkout for the installer, agent skill, screenshots and tests.

On Windows, run `Get-FileHash -Algorithm SHA256 .\paycycle-0.2.0-py3-none-any.whl` in PowerShell. Install only if the hash matches the line for that wheel in `SHA256SUMS` (letter case does not matter). Use the Windows Quick start commands above with the wheel path in place of `.` after `pip install`.

### Update an existing install

Stop the app and find the database file it was using. If you did not set `--db` or `PAYCYCLE_DB`, check `$XDG_DATA_HOME/paycycle/paycycle.db` when `XDG_DATA_HOME` is absolute, or `~/.local/share/paycycle/paycycle.db` otherwise.

On Linux or macOS, replace `/path/to/your/paycycle.db` in both examples with that same file. From the folder containing your current `.venv`, make a backup before updating. The `umask` keeps the backup private even with older Paycycle versions.

```sh
test -f "/path/to/your/paycycle.db" &&
  (umask 077; .venv/bin/paycycle --db "/path/to/your/paycycle.db" backup)
```

Continue only if the backup command succeeds. Copy the file it prints to a private folder **outside** `backups/` and check that the copy is there. Paycycle prunes the rotating `backups/` folder, so leaving the only copy there can lose your pre-upgrade snapshot.

Replace the example wheel path with the [verified download](#install-a-release-wheel), then reopen the same database. You do not need to use the same shell:

```sh
.venv/bin/python -m pip install --upgrade /path/to/paycycle-0.2.0-py3-none-any.whl &&
  test -f "/path/to/your/paycycle.db" &&
  .venv/bin/paycycle --db "/path/to/your/paycycle.db" serve --host 127.0.0.1 --port 8780
```

On Windows, use PowerShell in the folder containing your current `.venv`. Replace the two example paths with your existing database and verified wheel. Use a private folder that only your Windows account can access for the backup copy.

```powershell
$db = 'C:\path\to\paycycle.db'
if (-not (Test-Path -LiteralPath $db -PathType Leaf)) { throw 'Database not found' }
.\.venv\Scripts\paycycle.exe --db $db backup
if ($LASTEXITCODE -ne 0) { throw 'Backup failed' }
```

Copy the printed file outside `backups/` and check the copy before running:

```powershell
.\.venv\Scripts\python.exe -m pip install --upgrade 'C:\path\to\paycycle-0.2.0-py3-none-any.whl'
if ($LASTEXITCODE -ne 0) { throw 'Update failed' }
if (-not (Test-Path -LiteralPath $db -PathType Leaf)) { throw 'Database not found' }
.\.venv\Scripts\paycycle.exe --db $db serve --host 127.0.0.1 --port 8780
```

If you install from source, give `pip install --upgrade` the path to the new source folder instead of the wheel. The `scripts/install.sh` installer only creates new environments. Keep your database and backup outside the source and virtual environment folders.

### Start a real budget

Stop the demo. On Linux or macOS, this example creates a private folder for a new budget and stops if the folder already exists:

```sh
mkdir -m 700 "$HOME/my-paycycle-budget" &&
  .venv/bin/paycycle --db "$HOME/my-paycycle-budget/paycycle.db" serve --host 127.0.0.1 --port 8780
```

Open <http://127.0.0.1:8780>. Paycycle has no login, so keep it on localhost.

Use the same path each time you reopen or import into this budget. Without `--db` or `PAYCYCLE_DB`, `paycycle serve` opens or creates the [default database](#configuration) instead.

For CLI examples below, activate the virtual environment and set `PAYCYCLE_DB` to the same explicit file. `python -m paycycle` works the same as `paycycle`. To make a persistent fictional fixture instead, see [the agent skill guide](INSTALL.md).

## Import your statement

In the Revolut app, open the account and tap **Statement**. Choose **Excel/CSV**, select the date range and export the file.

Then either drop the file on the **Import** screen or run:

```sh
paycycle import ~/Downloads/account-statement.csv
```

You can import statements with overlapping dates. Paycycle matches rows it has already imported and updates them if they have changed. For example, a payment that went from pending to complete stays on one row. Paycycle backs up the database before every import.

[docs/importing.md](docs/importing.md) explains the columns, which accounts count toward spending, how moves to savings pockets are handled, and how to add a parser for another bank.

## Command line

| Command | What it does |
|---|---|
| `paycycle serve [--host H] [--port P]` | Run the web app (default `127.0.0.1:8780`). |
| `paycycle serve-demo [--port P]` | Run a temporary fictional budget on `127.0.0.1:8781` by default. |
| `paycycle demo [--force] [--payday DAY]` | Create a database with made-up demo data. |
| `paycycle import FILE` | Import a statement CSV. |
| `paycycle summary [--cycle DATE]` | Total spent, spending in and outside budgets, what is left, and a category breakdown. |
| `paycycle review` | Merchants that still need a category. |
| `paycycle file MERCHANT_KEY CATEGORY` | File every payment from a merchant and remember it. |
| `paycycle categories` | Groups, categories and this cycle's budgets. |
| `paycycle recurring` | Tracked and suggested recurring payments. |
| `paycycle transactions [--cycle D] [--category NAME] [--q TEXT] [--limit N]` | List payments. |
| `paycycle goals` | Savings goals and progress. |
| `paycycle digest` | The weekly digest text. |
| `paycycle backup` | Copy the database to `backups/` next to it and print the path. |

Data commands take `--json` for machine-readable output. Use `paycycle --db PATH COMMAND` to select a database for one command, including `serve`. `--db` overrides `PAYCYCLE_DB`. `serve-demo` does not accept a database path. Exit codes: 0 ok, 1 file or format problem, 2 bad input.

## Configuration

| Setting | Default | Where |
|---|---|---|
| Database file | `$XDG_DATA_HOME/paycycle/paycycle.db` if `XDG_DATA_HOME` is absolute, otherwise `~/.local/share/paycycle/paycycle.db` | `--db` first, then `PAYCYCLE_DB` |
| Listen address | `127.0.0.1` | `paycycle serve --host`, or `PAYCYCLE_HOST` |
| Port | `8780` | `paycycle serve --port`, or `PAYCYCLE_PORT` |
| Extra host names | none (only `localhost`, `127.0.0.1`, `[::1]`) | `PAYCYCLE_ALLOWED_HOSTS=budget.example.lan,192.168.1.20` |
| Cycle start day | 10 | Settings in the API, see below |
| Accounts that count | `Current` | Settings |
| Default planned income | 0 | Settings. The income box on the Categories screen sets it per cycle. |

Cycle start day, counted accounts and default income live in the database. Change them with the API:

```sh
curl -X PATCH http://127.0.0.1:8780/api/budget/settings \
  -H 'Content-Type: application/json' \
  -d '{"cycle_start_day": 25, "counted_products": "Current"}'
```

The start day is limited to 1 to 28 so every month has it.

## Embedding in another app

The UI is two plain files, `paycycle/static/budget.js` and `budget.css`, with no build step and no dependencies. Any page can host it:

```html
<link rel="stylesheet" href="budget.css">
<div id="view-budget-root"></div>
<script src="budget.js"></script>
<script>
  // api(path, {method, body}) must resolve to {status, ok, data}
  window.budgetTab.open(api);
  // later, when the view is hidden:
  window.budgetTab.clear();
</script>
```

- `open(api)` renders into `#view-budget-root`. `api` is your fetch wrapper. Paycycle calls it with paths under `/api/budget/` and, for writes, a `method` and a JSON-ready `body`.
- `clear()` stops timers and closes any open sheet or menu.
- All CSS is scoped under `#view-budget-root` with `bt-` class names. It reads colour and font variables (`--bg`, `--text`, `--accent`, `--font` and so on) from the host page. `paycycle/static/app.css` defines a complete set.
- The script uses no inline styles or scripts, so it runs under a strict Content Security Policy.

On the server side, include the FastAPI router in your app:

```python
from fastapi import FastAPI
from paycycle.api import router

app = FastAPI()
app.include_router(router)      # serves /api/budget/*
```

The router has no authentication and no cross-site request checks of its own. Your app must provide both. `paycycle/web.py` shows the checks the standalone app uses.

## Architecture

Python and SQLite on the server, one vanilla JavaScript file in the browser.

- `revolut.py` parses the CSV into normalised rows with stable ids. `importer.py` inserts or updates them, applies rules and split templates, and runs recurring detection.
- A SQL view, `ledger`, gives one row per payment, or one row per line of a split payment. Every report reads money from it, so splits are counted the same way everywhere.
- `rules.py` files payments and `cycles.py` calculates pay cycle dates. `catalog.py` handles categories, budgets and rollover. `reports.py` builds the overview, `goals.py` tracks savings progress, and `recurring.py` detects repeat payments.
- `api.py` is the JSON API, `web.py` the standalone server, `cli.py` the command line.

Money is always an integer number of cents. More in [docs/architecture.md](docs/architecture.md), and every endpoint is in [docs/api.md](docs/api.md).

## Privacy and security

- Paycycle has **no login**. Anyone who can reach the port can read and change your budget. Run it on `localhost` (the default), or put it behind your own authentication or VPN if you want to reach it from another device.
- The standalone server refuses requests for unknown host names (421) and write requests whose `Origin` or `Referer` is another site (403). This stops other web pages from using your browser to reach it. It does not replace a login.
- Pages are served with a strict Content Security Policy, `X-Frame-Options: DENY`, `nosniff` and `no-referrer`. The page loads nothing from other servers.
- On POSIX systems, Paycycle creates new databases and backups with `0600` permissions. SQLite uses the new database's permissions for its journal files. Paycycle sets the main database to `0600` after a successful open, but does not fix permissions on existing `-wal` or `-shm` files, old backups or existing folders. Keep budgets and backups in a private folder. On Windows, use folder access permissions to restrict access.
- The standalone app does not send data to other services. If you use the optional agent skill, its output enters the conversation and may reach the model provider. See [the agent skill guide](INSTALL.md).

See [SECURITY.md](SECURITY.md) to report a problem.

## What's next

These are plans, not features yet:

- A text chat with my own agent inside Paycycle, over my imported bank records. Kind of like banking apps have put in, but personal and private.
- Receipt importing.
- Price comparison tips, such as spotting that something I buy a lot of, like canned goods, is half the price at a shop down the road.

Smaller items on the list: more bank formats, multi-currency (only EUR rows count toward totals today), optional built-in login, and a settings screen for the cycle start day and counted accounts.

## Contributing

Bug reports and pull requests are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md) for the dev setup and test commands.

## License

MIT. See [LICENSE](LICENSE).
