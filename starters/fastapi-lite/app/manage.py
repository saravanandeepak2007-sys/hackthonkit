"""Interactive local user provisioning; passwords never enter command arguments."""

import argparse
import getpass

from sqlalchemy import select

from .core import Settings
from .db import Base, connect
from .models import User
from .security import password_hasher


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["init-db", "create-user"])
    parser.add_argument("--username")
    parser.add_argument("--read-only", action="store_true")
    args = parser.parse_args()
    engine, sessions = connect(Settings().database_url)
    try:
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
