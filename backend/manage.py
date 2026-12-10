"""Local-only operator commands. Run with python -m backend.manage."""

import argparse
from datetime import timedelta
from getpass import getpass

from fastapi import HTTPException
from pydantic import ValidationError

from backend.app import database_path, utc_now
from backend.auth import Registration, create_user
from backend.storage import connect, initialize, timestamp

DEMO_EVENTS = (
    ("TD-100", "After Hours Quartet", "The Lantern Room", "Concert", 49950, 12),
    ("TD-101", "The Paper Stage", "Studio Two", "Theatre", 25000, 0),
    ("TD-102", "Design in Practice", "Foundry Hall", "Conference", 35000, 25),
    ("TD-103", "Sunday Courts", "Eastside Arena", "Sports", 15000, 32),
)


def seed(path, now):
    with connect(path) as db:
        for offset, (code, name, venue, category, price, seats) in enumerate(
            DEMO_EVENTS, start=2
        ):
            start = (now + timedelta(days=offset)).replace(
                hour=13, minute=30, second=0, microsecond=0
            )
            db.execute(
                """INSERT INTO events(event_code,name,venue,category,starts_at,price_minor,seats_available)
                          VALUES(?,?,?,?,?,?,?) ON CONFLICT(event_code) DO NOTHING""",
                (code, name, venue, category, timestamp(start), price, seats),
            )


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser(
        "seed", help="Add four upcoming example events; preserve existing rows"
    )
    admin = commands.add_parser("admin", help="Provision a new local administrator")
    admin.add_argument("email")
    args = parser.parse_args(argv)
    path = database_path()
    initialize(path)
    if args.command == "seed":
        seed(path, utc_now())
        print("Sample events are ready.")
        return
    try:
        account = Registration(
            email=args.email, password=getpass("Admin password (10+ characters): ")
        )
        create_user(path, account, "admin")
    except ValidationError:
        parser.exit(1, "Enter a valid email and a password of 10 to 256 characters.\n")
    except HTTPException as error:
        parser.exit(1, error.detail + "\n")
    print("Admin account created.")


if __name__ == "__main__":
    main()
