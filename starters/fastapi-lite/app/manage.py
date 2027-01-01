"""Interactive local user provisioning; passwords never enter command arguments."""

import argparse
import getpass

from sqlalchemy import inspect, select

from .core import Settings
from .db import Base, connect
from .models import User
from .security import password_hasher


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["init-db", "create-user"])
    parser.add_argument("--username")
    parser.add_argument("--read-only", action="store_true")
    parser.add_argument(
        "--existing-schema", action="store_true", help="Require tables managed by migrations"
    )
    args = parser.parse_args()
    if args.existing_schema and args.command != "create-user":
        parser.error("--existing-schema is only valid with create-user")
    settings = Settings()
    engine, sessions = connect(settings.database_url, sqlite_timeout_ms=settings.sqlite_timeout_ms)
    try:
        if args.existing_schema:
            if set(Base.metadata.tables) - set(inspect(engine).get_table_names()):
                parser.error("Missing starter tables. Run the approved migrations first")
        else:
            Base.metadata.create_all(engine)
        if args.command == "create-user":
            if (
                not args.username
                or not args.username.isascii()
                or not 1 <= len(args.username) <= 80
            ):
                parser.error("Provide an ASCII --username of 1 to 80 characters")
            password = getpass.getpass("New password (at least 12 characters): ")
            if len(password) < 12 or password != getpass.getpass("Confirm password: "):
                parser.error("Password too short or confirmation differs")
            with sessions() as db:
                if db.scalar(select(User).where(User.username == args.username)):
                    parser.error("User already exists; nothing overwritten")
                db.add(
                    User(
                        username=args.username,
                        password_hash=password_hasher.hash(password),
                        can_write=not args.read_only,
                    )
                )
                db.commit()
        print("Completed:", args.command)
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
