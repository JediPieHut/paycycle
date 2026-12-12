# Try Paycycle with an agent

The optional Paycycle skill gives Hermes Agent or OpenClaw instructions for running a read-only helper for cycle summaries, category budgets and savings goals. Use a source checkout or the source archive for `skills/paycycle/`. The wheel does not include that directory. If used in a conversation, the results may reach the configured model provider. Start with a fictional budget.

## Make a fictional budget for the helper

[Install Paycycle](README.md#quick-start) first, then run these commands from the source folder. Use `demo` here because it leaves a fictional database for the helper to read. The separate `serve-demo` command in the README uses its own temporary database.

```sh
. .venv/bin/activate
fictional=$(mktemp -d) && export PAYCYCLE_DB="$fictional/budget.db" && paycycle demo
python skills/paycycle/read.py summary
```

Compare the result with `paycycle summary` while `PAYCYCLE_DB` still points to the fictional database. The helper also accepts `categories` and `goals`. Keep the database while you use the skill, then delete the directory created by `mktemp`.

## Add the skill to an agent

On the machine running the agent, choose the destination for one agent:

```sh
# Hermes Agent: use the active profile's skills directory if it differs.
destination="${HERMES_HOME:-$HOME/.hermes}/skills/paycycle"
# OpenClaw instead: use skills/paycycle under the active workspace.
# destination="$HOME/.openclaw/workspace/skills/paycycle"
```

From the Paycycle source folder, copy the two skill files:

```sh
mkdir -p "$(dirname "$destination")" &&
  mkdir "$destination" &&
  cp skills/paycycle/SKILL.md skills/paycycle/read.py "$destination/"
```

If the destination exists, the command leaves it alone. Inspect the existing skill before replacing it.

Run `hermes skills list` or `openclaw skills info paycycle --json` to check that your agent can find the skill. This does not test whether a model will select it.

Start a fresh agent session with `PAYCYCLE_DB` pointing to the fictional database and the Paycycle virtual environment first on `PATH`. If the agent service or desktop app does not inherit your shell environment, set `PAYCYCLE_DB` in the agent process and tell the agent the absolute path to the virtual environment's Python interpreter.

If you choose to try a model, ask in a private conversation: “What does Paycycle show as budget left before payday in my fictional budget?” The direct helper check above does not need a model or an account.

## Access to real budgets

Use a real budget only if you want its requested totals and labels to enter the agent conversation. The helper opens the explicitly chosen, up-to-date SQLite database in read-only mode. It does not copy, create or migrate it. SQLite may create or use its normal `-wal` and `-shm` sidecars. Do not select an untrusted database. The skill does not restrict any other shell or file access the agent already has.

To remove the integration, delete only the skill directory you created. This does not remove Paycycle or its budget.
