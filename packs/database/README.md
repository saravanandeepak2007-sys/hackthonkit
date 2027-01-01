## SQLite backup and recovery

Stop writers first. Use a protected directory outside source control on a local filesystem that supports hard links, such as NTFS. Supply the matching profile on both calls. This example uses Django. For FastAPI substitute `--profile fastapi`.

    python backup_sqlite.py --source demo.sqlite3 --destination ../snapshot.sqlite3 --profile django
    python backup_sqlite.py --source ../snapshot.sqlite3 --destination ../restored.sqlite3 --profile django

For unrelated databases sharing starter table names, use `--profile generic` for both copies. It still requires application tables and validates integrity and foreign keys. The helper always clears `django_session` in the copy. Keep the explicit starter profile for toolkit projects.

Always use a fresh destination. Run the helper even for an older snapshot because directly opening an old file can restore revoked sessions. Before publication the helper checks required tables and columns, SQLite integrity and foreign keys. It removes all Django sessions in the copy, leaving the source intact. The default deadline is 15 seconds. After a timeout stop writers and retry. A hard interruption may leave a private temporary directory for review.

Check restored accounts, password changes and permissions against changes since the snapshot before anyone signs in again. Keep every copy private. Set DJANGO_DB_PATH to the absolute restored path or set KIT_DATABASE_URL to the corresponding SQLite URL. Restart, authenticate afresh, verify owner isolation and previously saved data. Retain the original for rollback. Run `python -m unittest test_recovery` for the synthetic storage rehearsal.
