import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import select, update

from conftest import Person, publish_listing
from space_shape_api.config import get_settings
from space_shape_api.db import get_sessionmaker
from space_shape_api.modules.notifications.models import Notification
from space_shape_api.modules.saved_searches.alerts import handle_listing_published, run_digests
from space_shape_api.modules.saved_searches.models import SavedSearch
from space_shape_api.worker import run_once

API = "/api/v1/saved-searches"


async def save(client, who: Person, frequency="daily", name="Rentals", **criteria):
    response = await client.post(
        API,
        headers=who.headers,
        json={"name": name, "frequency": frequency, "criteria": {"country": "KE"} | criteria},
    )
    assert response.status_code == 201, response.text
    return response.json()


async def notes(who: Person, kind: str) -> list[Notification]:
    async with get_sessionmaker()() as session:
        return list(
            await session.scalars(
                select(Notification).where(
                    Notification.user_id == who.id, Notification.kind == kind
                )
            )
        )


async def test_saved_searches_belong_to_their_owner(client, alice: Person, bob: Person):
    created = await save(
        client,
        alice,
        "instant",
        country="ke",
        listing_kind="rent",
        max_usd=500_000,
    )
    assert created["criteria"] == {"country": "KE", "listing_kind": "rent", "max_usd": 500_000}
    assert created["frequency"] == "instant"

    assert [s["id"] for s in (await client.get(API, headers=alice.headers)).json()] == [
        created["id"]
    ]
    assert (await client.get(API, headers=bob.headers)).json() == []
    one = f"{API}/{created['id']}"
    assert (
        await client.patch(one, headers=bob.headers, json={"name": "mine now"})
    ).status_code == 404
    assert (await client.delete(one, headers=bob.headers)).status_code == 404

    changed = await client.patch(
        one, headers=alice.headers, json={"name": "Cheap rentals", "frequency": "weekly"}
    )
    assert changed.json()["name"] == "Cheap rentals" and changed.json()["frequency"] == "weekly"
    assert (await client.delete(one, headers=alice.headers)).status_code == 204
    assert (await client.get(API, headers=alice.headers)).json() == []
    assert (await client.get(API)).status_code == 401


async def test_saved_search_input_is_validated(client, alice: Person, monkeypatch):
    def body(**kw):
        return {"name": "x", "criteria": {"country": "KE"}} | kw

    assert (
        await client.post(API, headers=alice.headers, json=body(criteria={"country": "ZZ"}))
    ).status_code == 422
    assert (
        await client.post(
            API, headers=alice.headers, json=body(criteria={"country": "KE", "owner_id": "x"})
        )
    ).status_code == 422
    assert (
        await client.post(API, headers=alice.headers, json=body(frequency="hourly"))
    ).status_code == 422
    assert (await client.post(API, headers=alice.headers, json=body(name=""))).status_code == 422
    assert (
        await client.post(API, headers=alice.headers, json=body(user_id=str(uuid.uuid4())))
    ).status_code == 422
    kept = await client.post(
        API,
        headers=alice.headers,
        json=body(criteria={"country": "KE", "limit": 5, "sort": "price_usd_asc", "cursor": "abc"}),
    )
    assert kept.json()["criteria"] == {"country": "KE"}  # paging options are not part of a search

    monkeypatch.setattr(get_settings(), "saved_searches_per_user", 1)
    over = await client.post(API, headers=alice.headers, json=body())
    assert over.json()["error"]["code"] == "too_many_saved_searches"


async def test_instant_alerts_only_reach_matching_searches(client, alice, bob, staff):
    fits = await save(client, bob, "instant", name="Fits", listing_kind="rent", max_usd=100_000)
    too_cheap = await save(client, bob, "instant", name="Too cheap", max_usd=50_000)
    too_pricey = await save(client, bob, "instant", name="Too pricey", min_usd=500_000)
    wrong_kind = await save(client, bob, "instant", name="For sale", listing_kind="sale")
    daily = await save(client, bob, "daily", name="Daily digest only")
    await save(client, alice, "instant", name="Owner's own search")

    await publish_listing(client, alice, staff, title="Cosy flat in Westlands")  # about 930 USD
    await run_once()

    matched = {n.payload["saved_search_id"] for n in await notes(bob, "saved_search.match")}
    assert matched == {fits["id"]}
    for other in (too_cheap, too_pricey, wrong_kind, daily):
        assert other["id"] not in matched
    assert (
        await notes(alice, "saved_search.match") == []
    )  # never alert people about their own listing


async def test_a_matching_instant_search_gets_one_alert_even_if_the_event_repeats(
    client, alice, bob, staff
):
    await save(client, bob, "instant", name="Any rental", listing_kind="rent")
    listing = await publish_listing(client, alice, staff, title="Lovely flat near the park")
    await run_once()
    async with get_sessionmaker()() as session:
        await handle_listing_published(session, {"listing_id": listing})  # a retried event
        await session.commit()

    hits = await notes(bob, "saved_search.match")
    assert len(hits) == 1
    assert (
        hits[0].payload["listing_id"] == listing
        and hits[0].payload["title"] == "Lovely flat near the park"
    )
    feed = (await client.get("/api/v1/notifications", headers=bob.headers)).json()
    assert feed["unread_count"] == 1


async def test_listings_taken_down_before_the_alert_runs_are_skipped(client, alice, bob, staff):
    await save(client, bob, "instant", name="Any rental")
    listing = await publish_listing(client, alice, staff, title="Removed before alerting")
    await client.post(
        f"/api/v1/admin/listings/{listing}/decision",
        headers=staff.headers,
        json={"decision": "remove", "reason": "Misleading"},
    )
    await run_once()
    assert await notes(bob, "saved_search.match") == []


async def test_daily_digests_group_new_listings_and_wait_for_their_turn(client, alice, bob, staff):
    search = await save(client, bob, "daily", name="Weekly look", listing_kind="rent")
    async with get_sessionmaker()() as session:
        await session.execute(
            update(SavedSearch)
            .where(SavedSearch.id == uuid.UUID(search["id"]))
            .values(created_at=datetime.now(UTC) - timedelta(days=2))
        )
        await session.commit()

    first = await publish_listing(client, alice, staff, title="First new rental home")
    second = await publish_listing(client, alice, staff, title="Second new rental home")
    await publish_listing(client, alice, staff, title="A home for sale", listing_kind="sale")

    async with get_sessionmaker()() as session:
        assert await run_digests(session, "daily") == 1
        assert await run_digests(session, "daily") == 0  # not due again yet
        await session.commit()
    digest = (await notes(bob, "saved_search.digest"))[0]
    assert digest.payload["count"] == 2
    assert set(digest.payload["listing_ids"]) == {first, second}

    third = await publish_listing(client, alice, staff, title="Third new rental home")
    async with get_sessionmaker()() as session:
        await session.execute(
            update(SavedSearch).values(last_digest_at=datetime.now(UTC) - timedelta(days=2))
        )
        await session.commit()
        assert await run_digests(session, "daily") == 1
        await session.commit()
    latest = (await notes(bob, "saved_search.digest"))[-1]
    assert latest.payload["count"] == 1 and latest.payload["listing_ids"] == [
        third
    ]  # earlier ones not repeated


async def test_digests_respect_frequency_filters_and_ownership(client, alice, bob, staff):
    weekly = await save(client, bob, "weekly", name="Weekly")
    paused = await save(client, bob, "off", name="Paused")
    narrow = await save(client, bob, "daily", name="Huge homes", min_usd=10**9)
    own = await save(client, alice, "daily", name="Mine")
    async with get_sessionmaker()() as session:
        await session.execute(
            update(SavedSearch).values(created_at=datetime.now(UTC) - timedelta(days=3))
        )
        await session.commit()

    await publish_listing(client, alice, staff, title="A rental that is new")
    async with get_sessionmaker()() as session:
        assert (
            await run_digests(session, "daily") == 0
        )  # the only daily searches match nothing or are the owner's
        assert await run_digests(session, "weekly") == 1
        await session.commit()
    assert {weekly["id"], paused["id"], narrow["id"], own["id"]} >= {
        n.payload["saved_search_id"] for n in await notes(bob, "saved_search.digest")
    }
    assert [n.payload["saved_search_id"] for n in await notes(bob, "saved_search.digest")] == [
        weekly["id"]
    ]
    assert await notes(alice, "saved_search.digest") == []
