# Persistence, Git workflow and restore

The source, AGENTS.md, local skills, contracts, mocks, collections, manifests and scripts are ordinary files in this repository. They remain on this Windows account's disk independently of the Codex login. Virtual environments and databases also remain local, but are deliberately ignored by Git. Services must be restarted when their processes exit. Files on one laptop are not a backup.

Codex model access, entitlements, cloud sessions, account-connected plugins and OAuth grants may differ after changing accounts. GitHub, Supabase, Appwrite and deployment services have their own identities and policies. MCP configuration can be portable but credentials/trust may need to be established again. The optional documentation MCP is commented out; local development does not require it. [Official config documentation](https://learn.chatgpt.com/docs/config-file/config-basic) explains trusted project settings, and [skill documentation](https://learn.chatgpt.com/docs/build-skills) describes portable skill metadata.

## Git readiness

This toolkit has its own repository on main. The original 67 paths are staged. Level 2 edits are unstaged and new files are untracked. Inspect `git status --short --untracked-files=all`, `git diff` and `git diff --cached` from this directory. Review new files individually and include them in any source backup. The initial commit and remote setup require explicit approval. Review API and migration changes before merging.

Until a commit exists, Git cannot restore files from history. Preserve an approved offline copy of the source folder. After the initial commit is authorized, keep a second local clone or Git bundle on a separate device. Git backups contain source history, not ignored databases or credentials. The toolkit now resides at D:\hackathon-backend-kit; run Git commands from that repository root.

## Reproduce on another machine

1. Restore the source folder or clone the authorized repository.
2. Install a compatible Python 3.11 x64 and Git if missing (system changes require approval). Do not copy a virtual environment between computers.
3. Run `python scripts/setup.py` from the toolkit root. With Node.js 24 and npm installed, run `python scripts/setup_level2.py --native` and `python scripts/verify_level2.py`. For starter checks alone, run `python scripts/verify.py`.
4. Generate new local configuration and credentials using starter instructions. Restore databases separately if needed.
5. Start a chosen server and check `/health`, actual CRUD and the frontend.

For offline reinstallation, predownload both lockfiles' wheels into an ignored `backups/wheels` directory using each environment's `python -m pip download -r requirements.lock --dest PATH`. Preserve matching Python/Windows architecture. Then run `python scripts/setup.py --wheelhouse PATH`. Wheel downloads/offline reinstall were not performed in this setup. Existing installed environments already operate locally.

## Database backup and restore

Run `python scripts/backup_sqlite.py --source PATH_TO_DATABASE --destination PATH_TO_NEW_BACKUP` to use SQLite's consistent backup API. The destination must not exist. Keep backups outside Git and protect them like credentials because user password hashes/private records may be present.

Copy the snapshot through the same helper into a new path. Use --profile django or --profile fastapi to require the starter schema. Auto detection treats shared table names as starter evidence. For unrelated applications with overlapping names such as users, supply --profile generic on both calls. It skips only starter column and table matching. The django_session table name remains reserved for session removal. It checks SQLite integrity and foreign keys, purges restored Django sessions on the copy, and publishes exclusively on a local filesystem with hard links. The default timeout is 15 seconds. Never point a server directly at an old snapshot. Verify that users, password changes and permissions match current policy before restarting. Require fresh logins.

After these checks, configure KIT_DATABASE_URL or DJANGO_DB_PATH to point at that copy, and run integrity/application checks. Stop application writers before changing a live database path. Never overwrite a live database as an automated restore step. Test the complete user journey after restoration.

## Manual account-switch test (not performed)

Save work, review local Git state and preserve a backup first. Do not put account credentials in repository files.

1. Run `python scripts/verify_level2.py` with account A. Keep separate copies of `reports/level2.json`, `quality.json`, `verification.json` and `native.json` from the reports directory. A new run replaces these files.
2. Manually sign out and sign in using the supported Codex interface; these commands are never invoked by setup/verification.
3. Reopen this directory with account B. Ask it to read AGENTS.md and list the four local skills and starter commands.
4. Run `python scripts/verify_level2.py` again. Compare exit codes, test counts, reviewed warnings and native status codes with account A. The command starts and stops disposable servers.
5. Reauthorize only optional account-connected services that need it.

On this computer `codex.cmd` is available while PowerShell policy blocks `codex.ps1`. No execution policy was changed. Do not assume chat history, tool entitlements or cloud sessions transfer. File persistence and account-switch operation are separate claims; a real authorized switch is still required to prove the latter.

Level 2 adds repository-local quality/native-tool locks and configuration. Use `python scripts/setup_level2.py --native` after restoring source, then `python scripts/verify_level2.py` before and after any manual account switch. CLI configuration does not depend on a Codex identity.
