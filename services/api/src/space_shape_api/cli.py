"""Operational commands: load development reference data, grant staff access, export OpenAPI."""

import argparse
import asyncio
import json
import sys
import uuid
from datetime import date
from decimal import Decimal
from pathlib import Path

from sqlalchemy.dialects.postgresql import insert

import space_shape_api.models  # noqa: F401  (commands run outside the web app, so load the tables)
from space_shape_api.config import get_settings
from space_shape_api.db import get_sessionmaker
from space_shape_api.modules.identity.models import Profile
from space_shape_api.modules.reference.models import Currency, FxRate, Market, Place
from space_shape_api.modules.tours.models import TourProvider

_NAMESPACE = uuid.UUID("6f1c2a54-0d8e-4b57-9a53-2f6e0a1d7c10")


async def seed_dev(directory: Path) -> None:
    settings = get_settings()
    if settings.environment in ("staging", "production"):
        raise SystemExit("seed-dev only runs in local and test environments")
    data = json.loads((directory / "reference.json").read_text())
    async with get_sessionmaker()() as session:
        for row in data["currencies"]:
            await session.execute(insert(Currency).values(**row).on_conflict_do_nothing())
        for row in data["markets"]:
            await session.execute(insert(Market).values(**row).on_conflict_do_nothing())
        for row in data["fx_rates"]:
            values = {
                "currency": row["currency"],
                "as_of": date.fromisoformat(row["as_of"]),
                "usd_per_unit": Decimal(row["usd_per_unit"]),
            }
            await session.execute(insert(FxRate).values(**values).on_conflict_do_nothing())
        for row in data.get("tour_providers", []):
            await session.execute(insert(TourProvider).values(**row).on_conflict_do_nothing())
        ids = {p["key"]: uuid.uuid5(_NAMESPACE, p["key"]) for p in data["places"]}
        for place in data["places"]:  # parents are listed before their children
            values = {k: v for k, v in place.items() if k not in ("key", "parent")}
            values["id"] = ids[place["key"]]
            values["parent_id"] = ids[place["parent"]] if place["parent"] else None
            await session.execute(insert(Place).values(**values).on_conflict_do_nothing())
        await session.commit()
    print(f"seeded {len(data['places'])} places and {len(data['markets'])} market(s)")


async def send_digests(frequency: str) -> None:
    from space_shape_api.modules.saved_searches.alerts import run_digests

    async with get_sessionmaker()() as session:
        sent = await run_digests(session, frequency)
        await session.commit()
    print(f"sent {sent} {frequency} digest(s)")


async def grant_staff(user_id: uuid.UUID) -> None:
    async with get_sessionmaker()() as session:
        await session.execute(
            insert(Profile)
            .values(id=user_id, is_staff=True)
            .on_conflict_do_update(index_elements=[Profile.id], set_={"is_staff": True})
        )
        await session.commit()
    print(f"{user_id} is now platform staff")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="space-api")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("seed-dev", help="load development reference data")
    staff = sub.add_parser("grant-staff", help="mark a user as platform staff")
    staff.add_argument("user_id", type=uuid.UUID)
    sub.add_parser("openapi", help="print the OpenAPI document")
    digest = sub.add_parser("alerts", help="send saved-search digests (run from a scheduler)")
    digest.add_argument("frequency", choices=["daily", "weekly"])
    work = sub.add_parser("worker", help="process background events (media, and more later)")
    work.add_argument("--once", action="store_true", help="drain pending events and exit")
    args = parser.parse_args(argv)

    if args.command == "seed-dev":
        asyncio.run(seed_dev(Path(get_settings().seed_dir)))
    elif args.command == "grant-staff":
        asyncio.run(grant_staff(args.user_id))
    elif args.command == "alerts":
        asyncio.run(send_digests(args.frequency))
    elif args.command == "worker":
        from space_shape_api.logging_config import configure_logging
        from space_shape_api.worker import run_forever, run_once

        configure_logging(get_settings().log_level)
        asyncio.run(run_once(batch_size=1000) if args.once else run_forever())
    else:
        from space_shape_api.main import app

        json.dump(app.openapi(), sys.stdout, indent=2)
        sys.stdout.write("\n")


if __name__ == "__main__":
    main()
