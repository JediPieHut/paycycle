# Contributing

Bug reports, parsers for new bank formats and small, focused pull requests are welcome.

## Set up

To submit a pull request, fork Paycycle on GitHub and clone your fork using the URL under **Code**. For a local checkout only, use the clone command in the [quick start](README.md#quick-start). With Python 3.11 or newer and `venv` available, run these commands from the parent of the checkout on Linux or macOS. Use an unused virtual environment path.

```sh
cd paycycle
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[dev]'
```

Start the fictional demo and open <http://127.0.0.1:8781>:

```sh
paycycle serve-demo
```

The demo blocks statement imports and discards its temporary budget on exit. For tests that need a persistent fixture, see the [fictional budget commands](INSTALL.md#make-a-fictional-budget-for-the-helper). The server reads `paycycle/static/` from disk, so reload the page after editing `budget.js` or `budget.css`.

## Tests

```sh
python -m pytest -q            # Python: API, import, rules, cycles, rollover, splits, goals, web guards, CLI
node --test tests/*.test.js    # JavaScript helpers in budget.js (Node 22, as in CI)
```

CI runs the suites on pushes and pull requests, with Python 3.11, 3.12 and 3.13 and a separate Node 22 job. Include the failing command and expected result in a bug report. Use a fictional fixture rather than a real statement or budget.

## Guidelines

- **Money is integer cents.** Never use floats for amounts. Parse with `money.to_cents()`.
- **Read money from the `ledger` view**, not directly from `transactions`. The view handles splits and excludes rows where both the amount and fee are zero.
- **Validate on the server.** `catalog.py`, `goals.py` and `rules.py` check every input. The browser is never trusted.
- **Keep the UI dependency-free.** `budget.js` has no build step. Build the DOM with `textContent` and attributes rather than HTML strings. Set styles through the CSSOM because the page runs under a CSP without `unsafe-inline`.
- **Scope CSS** under `#view-budget-root` and prefix classes with `bt-`, so the UI can be embedded in other pages.
- **Never commit real financial data.** Test fixtures and demo data are made up. Use fictional merchants and round numbers.
- Add or update tests with every change in behaviour.

## Adding a bank format

See [docs/importing.md](docs/importing.md#adding-another-bank). Include a parser, a fictional fixture and tests in the same pull request.

## Commit messages

Start with a short imperative subject line ("Add N26 CSV parser"). Add a body if the reason for the change is not obvious.
