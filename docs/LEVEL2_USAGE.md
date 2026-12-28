# Level 2 commands

Run these commands from the toolkit root with Python 3.11, Git, Node.js 24 and npm on PATH. The first install needs access to package registries unless the required packages are cached. Local verification requires no Codex login, GitHub connection, API key or desktop API client.

```powershell
python scripts/setup.py
python scripts/setup_level2.py --native
python scripts/verify_level2.py
```

The first two commands reuse or create repository-local Python environments and install exact versions from lockfiles. The native option uses `npm ci --ignore-scripts` to rebuild `tools/node/node_modules` from its lockfile. It leaves starter databases and local configuration in place. The project declares Node 22 or newer. Only Node 24 was tested.

**Use only trusted local inputs.** Review the [current risks and tested dependency overrides](LEVEL2_FINAL_STATUS.md#npm-security-review) before using the CLIs. The [earlier audit](LEVEL2_DEPENDENCY_FINDINGS.json) describes the pre-override lock. Keep these tools separate from production services. Never use personal credentials, untrusted collections or sensitive API data. To skip native tools, omit `--native` and use the first two checks below.

## Individual checks

| Command | What it runs |
| --- | --- |
| `python scripts/quality.py` | Ruff lint, format check and Bandit review |
| `python scripts/verify.py` | Starter and toolkit tests, frontend contract checks, SQLite restart, migration checks and Git hygiene |
| `python scripts/run_native.py` | Real Mockoon import, schema validation and HTTP checks, then ten Bruno requests against FastAPI |
| `python scripts/verify_level2.py` | All three checks and a combined exit code |

The native harness uses loopback ports and a temporary SQLite database. Synthetic passwords are generated in memory and passed to Bruno through its child environment. Request headers and CLI output are excluded from saved Bruno results. [Mock instructions](../mocks/README.md) explain the standalone server and contract regeneration. The [Stitch guide](STITCH_INTEGRATION.md) covers browser integration and its remaining checks.

Ignored `reports/` holds local run evidence. Check `reports/level2.json` and the matching phase reports. Re-running checks replaces their results. Bandit writes every finding to `reports/bandit.json`. The review gate accepts only documented low-severity entries with matching file, rule and source context, once per reviewed occurrence. New or changed entries, higher severities and scan errors fail. Inspect the full call site before updating `tools/quality/bandit-reviewed.json`.

To refresh advisory status, run `npm.cmd audit --json` from `tools/node` with registry access. Review the proposed changes before updating packages. A passing local workflow does not include this online audit.

## Reuse in a new project

In the approved project's virtual environment, install the toolkit's `tools/quality/requirements.lock`. Adapt `pyproject.toml` to the project and run these check-only commands.

```powershell
python -m ruff check .
python -m ruff format --check .
python -m bandit -r app -c pyproject.toml -f json -o bandit.json
```

For Django replace `app` with the actual config and application packages. Adjust test and generated-file exclusions. Inspect findings before applying fixes. Review subprocess calls independently in the new project.

## Portability and CI

See [manual account-switch validation](PERSISTENCE.md#manual-account-switch-test-not-performed). Recreate environments from the locks on another machine. Backup copies must include new untracked files.

The [workflow](../.github/workflows/backend-quality.yml) installs locked packages and runs all three checks with read-only repository access on standard Ubuntu runners. The local YAML test checks structure and pins. Hosted execution needs a separately authorized GitHub repository and enabled Actions. Check account usage limits before enabling runs.

For upstream details see [Ruff configuration](https://docs.astral.sh/ruff/configuration/), [Bandit configuration](https://bandit.readthedocs.io/en/latest/config.html), [Mockoon CLI](https://github.com/mockoon/mockoon/blob/main/packages/cli/README.md), [Bruno run options](https://docs.usebruno.com/bru-cli/run/options) and [npm audit](https://docs.npmjs.com/cli/v11/commands/npm-audit/).
