"""Opt-in local PostgreSQL smoke test. No starter database settings are changed."""

import argparse
from contextlib import closing


def exercise(connection):
    if connection.autocommit:
        raise ValueError("A fresh transactional connection is required")
    try:
        with connection.cursor() as cursor:
            cursor.execute("SET LOCAL statement_timeout = '5s'")
            cursor.execute("SET LOCAL lock_timeout = '2s'")
            cursor.execute("CREATE TEMP TABLE demo_owner(id integer PRIMARY KEY) ON COMMIT DROP")
            cursor.execute(
                "CREATE TEMP TABLE demo_task(id integer PRIMARY KEY, owner_id integer NOT NULL "
                "REFERENCES pg_temp.demo_owner(id), title text NOT NULL) ON COMMIT DROP"
            )
            cursor.execute("INSERT INTO pg_temp.demo_owner VALUES (1), (2)")
            cursor.execute("INSERT INTO pg_temp.demo_task VALUES (1, %s, %s)", (1, "Synthetic"))
            cursor.execute(
                "UPDATE pg_temp.demo_task SET title = %s WHERE id = %s AND owner_id = %s",
                ("Other", 1, 2),
            )
            if cursor.rowcount != 0:
                raise RuntimeError("Owner isolation failed")
            cursor.execute("SELECT title FROM pg_temp.demo_task WHERE owner_id = %s", (1,))
            if cursor.fetchall() != [("Synthetic",)]:
                raise RuntimeError("Unexpected projection")
            cursor.execute("SAVEPOINT orphan")
            try:
                cursor.execute("INSERT INTO pg_temp.demo_task VALUES (2, 3, 'Invalid')")
            except Exception as exc:
                if (getattr(exc, "sqlstate", None) or getattr(exc, "pgcode", None)) != "23503":
                    raise
                cursor.execute("ROLLBACK TO SAVEPOINT orphan")
            else:
                raise RuntimeError("Missing foreign key")
    finally:
        connection.rollback()


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--approved", required=True, action="store_true")
    parser.parse_args()
    try:
        import psycopg as driver
    except ImportError:
        import psycopg2 as driver
    try:
        with closing(
            driver.connect(
                host="127.0.0.1",
                hostaddr="127.0.0.1",
                port=5432,
                dbname="postgres",
                connect_timeout=3,
                options="-c search_path=pg_catalog,pg_temp",
            )
        ) as connection:
            exercise(connection)
    except driver.Error as exc:
        code = getattr(exc, "sqlstate", None) or getattr(exc, "pgcode", None)
        reason = (
            "local authentication required"
            if "no password supplied" in str(exc)
            else "connection or SQL failure"
        )
        parser.exit(2, f"PostgreSQL probe incomplete ({code or reason}). Check local access.\n")
    print("PASS loopback PostgreSQL temporary tables, owner filter, foreign key and rollback")


if __name__ == "__main__":
    main()
