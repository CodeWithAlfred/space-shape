import uuid

from sqlalchemy import select

from conftest import Person, listing_payload, place_id, publish_listing
from space_shape_api.config import get_settings
from space_shape_api.db import get_sessionmaker
from space_shape_api.outbox import OutboxEvent


async def inquire(client, who: Person, listing_id: str, body: str = "Is it still available?"):
    return await client.post(
        f"/api/v1/listings/{listing_id}/inquiries", headers=who.headers, json={"body": body}
    )


async def test_inquiries_need_sign_in_and_a_listing_the_public_can_see(
    client, alice: Person, bob: Person
):
    draft = (
        await client.post(
            "/api/v1/listings",
            headers=alice.headers,
            json=listing_payload(await place_id(client)),
        )
    ).json()["id"]
    assert (await inquire(client, bob, draft)).status_code == 404
    assert (
        await client.post(f"/api/v1/listings/{draft}/inquiries", json={"body": "hi"})
    ).status_code == 401
    assert (await inquire(client, bob, str(uuid.uuid4()))).status_code == 404


async def test_an_inquiry_opens_one_thread_that_is_reused(client, alice, bob, staff):
    listing = await publish_listing(client, alice, staff)
    first = await inquire(client, bob, listing, "Hello, is it available?")
    assert first.status_code == 201
    thread = first.json()["conversation_id"]
    assert first.json()["message"]["mine"] is True

    second = await inquire(client, bob, listing, "Also, are pets allowed?")
    assert second.json()["conversation_id"] == thread

    seen_by_owner = (await client.get("/api/v1/conversations", headers=alice.headers)).json()[
        "items"
    ]
    assert len(seen_by_owner) == 1
    entry = seen_by_owner[0]
    assert entry["unread_count"] == 2 and entry["listing"]["id"] == listing
    assert entry["other"]["id"] == str(bob.id)
    assert entry["last_message"]["preview"] == "Also, are pets allowed?"
    assert entry["last_message"]["mine"] is False

    seen_by_buyer = (await client.get("/api/v1/conversations", headers=bob.headers)).json()[
        "items"
    ][0]
    assert seen_by_buyer["unread_count"] == 0 and seen_by_buyer["other"]["id"] == str(alice.id)


async def test_you_cannot_send_an_inquiry_about_your_own_listing(client, alice, staff):
    listing = await publish_listing(client, alice, staff)
    response = await inquire(client, alice, listing)
    assert response.status_code == 422 and response.json()["error"]["code"] == "own_listing"


async def test_replies_and_read_state(client, alice, bob, staff):
    listing = await publish_listing(client, alice, staff)
    thread = (await inquire(client, bob, listing)).json()["conversation_id"]
    base = f"/api/v1/conversations/{thread}"

    reply = await client.post(
        f"{base}/messages", headers=alice.headers, json={"body": "Yes, come and see it."}
    )
    assert reply.status_code == 201 and reply.json()["sender_id"] == str(alice.id)
    mine = (await client.get("/api/v1/conversations", headers=bob.headers)).json()["items"][0]
    assert mine["unread_count"] == 1

    assert (await client.post(f"{base}/read", headers=bob.headers)).status_code == 204
    mine = (await client.get("/api/v1/conversations", headers=bob.headers)).json()["items"][0]
    assert mine["unread_count"] == 0
    # Replying counts as having read the thread, so the owner has nothing unread yet.
    owner_view = (await client.get("/api/v1/conversations", headers=alice.headers)).json()["items"][
        0
    ]
    assert owner_view["unread_count"] == 0
    follow_up = await client.post(
        f"{base}/messages", headers=bob.headers, json={"body": "Great, thanks."}
    )
    assert follow_up.status_code == 201
    owner_view = (await client.get("/api/v1/conversations", headers=alice.headers)).json()["items"][
        0
    ]
    assert owner_view["unread_count"] == 1

    messages = (await client.get(f"{base}/messages", headers=bob.headers)).json()
    assert [m["body"] for m in messages["items"]] == [
        "Great, thanks.",
        "Yes, come and see it.",
        "Is it still available?",
    ]
    assert [m["mine"] for m in messages["items"]] == [True, False, True]


async def test_only_the_two_people_in_a_thread_can_read_or_write(client, alice, bob, staff):
    listing = await publish_listing(client, alice, staff)
    thread = (await inquire(client, bob, listing)).json()["conversation_id"]
    stranger = Person()
    base = f"/api/v1/conversations/{thread}"
    assert (await client.get(f"{base}/messages", headers=stranger.headers)).status_code == 404
    assert (
        await client.post(f"{base}/messages", headers=stranger.headers, json={"body": "hi"})
    ).status_code == 404
    assert (await client.post(f"{base}/read", headers=stranger.headers)).status_code == 404
    assert (await client.get("/api/v1/conversations", headers=stranger.headers)).json()[
        "items"
    ] == []
    assert (await client.get(f"{base}/messages")).status_code == 401


async def test_message_bodies_are_validated(client, alice, bob, staff, monkeypatch):
    listing = await publish_listing(client, alice, staff)
    for body in ("", "   ", "x" * 20001):
        assert (await inquire(client, bob, listing, body)).status_code == 422, body
    forged = await client.post(
        f"/api/v1/listings/{listing}/inquiries",
        headers=bob.headers,
        json={"body": "hi", "sender_id": str(alice.id)},
    )
    assert forged.status_code == 422

    monkeypatch.setattr(get_settings(), "message_max_length", 20)
    long = await inquire(client, bob, listing, "x" * 21)
    assert long.json()["error"]["code"] == "message_too_long"
    ok = await inquire(client, bob, listing, "  trimmed  ")
    assert ok.json()["message"]["body"] == "trimmed"


async def test_rate_limits(client, alice, bob, staff, monkeypatch):
    settings = get_settings()
    first = await publish_listing(client, alice, staff, title="First home for rent")
    second = await publish_listing(client, alice, staff, title="Second home for rent")

    monkeypatch.setattr(settings, "messaging_messages_per_minute", 2)
    assert (await inquire(client, bob, first, "one")).status_code == 201
    assert (await inquire(client, bob, first, "two")).status_code == 201
    limited = await inquire(client, bob, first, "three")
    assert limited.status_code == 429 and limited.json()["error"]["code"] == "rate_limited"

    monkeypatch.setattr(settings, "messaging_messages_per_minute", 100)
    monkeypatch.setattr(settings, "messaging_new_conversations_per_day", 1)
    capped = await inquire(client, bob, second, "new thread")
    assert capped.status_code == 429


async def test_blocking_stops_messages_both_ways_without_revealing_who_blocked(
    client, alice, bob, staff
):
    listing = await publish_listing(client, alice, staff)
    other = await publish_listing(client, alice, staff, title="Another home to rent")
    thread = (await inquire(client, bob, listing)).json()["conversation_id"]

    blocked = await client.post(
        "/api/v1/blocks", headers=alice.headers, json={"user_id": str(bob.id)}
    )
    assert blocked.status_code == 201 and blocked.json()["user"]["id"] == str(bob.id)
    again = await client.post(
        "/api/v1/blocks", headers=alice.headers, json={"user_id": str(bob.id)}
    )
    assert again.status_code == 201  # blocking twice is harmless

    send = f"/api/v1/conversations/{thread}/messages"
    from_buyer = await client.post(send, headers=bob.headers, json={"body": "hello?"})
    from_owner = await client.post(send, headers=alice.headers, json={"body": "go away"})
    new_thread = await inquire(client, bob, other)
    assert from_buyer.status_code == from_owner.status_code == new_thread.status_code == 403
    assert from_buyer.json()["error"] == from_owner.json()["error"] | {
        "request_id": from_buyer.json()["error"]["request_id"]
    }
    assert new_thread.json()["error"]["code"] == "cannot_message"

    assert [
        b["user"]["id"] for b in (await client.get("/api/v1/blocks", headers=alice.headers)).json()
    ] == [str(bob.id)]
    assert (await client.get("/api/v1/blocks", headers=bob.headers)).json() == []

    assert (
        await client.delete(f"/api/v1/blocks/{bob.id}", headers=alice.headers)
    ).status_code == 204
    assert (
        await client.post(send, headers=bob.headers, json={"body": "hello again"})
    ).status_code == 201


async def test_blocking_rules(client, alice):
    me = await client.post("/api/v1/blocks", headers=alice.headers, json={"user_id": str(alice.id)})
    assert me.status_code == 422
    nobody = await client.post(
        "/api/v1/blocks", headers=alice.headers, json={"user_id": str(uuid.uuid4())}
    )
    assert nobody.status_code == 404


async def test_conversation_and_message_lists_are_paged(client, alice, bob, staff):
    listings = [
        await publish_listing(client, alice, staff, title=f"Home number {n} to rent")
        for n in range(3)
    ]
    threads = [
        (await inquire(client, bob, listing, f"About home {n}")).json()["conversation_id"]
        for n, listing in enumerate(listings)
    ]
    await client.post(
        f"/api/v1/conversations/{threads[0]}/messages", headers=bob.headers, json={"body": "bump"}
    )

    first = (
        await client.get("/api/v1/conversations", headers=bob.headers, params={"limit": 2})
    ).json()
    assert [c["id"] for c in first["items"]] == [threads[0], threads[2]]  # latest activity first
    second = (
        await client.get(
            "/api/v1/conversations",
            headers=bob.headers,
            params={"limit": 2, "cursor": first["next_cursor"]},
        )
    ).json()
    assert [c["id"] for c in second["items"]] == [threads[1]] and second["next_cursor"] is None
    assert second["items"][0]["listing"]["title"] == "Home number 1 to rent"

    for n in range(4):
        await client.post(
            f"/api/v1/conversations/{threads[1]}/messages",
            headers=bob.headers,
            json={"body": f"m{n}"},
        )
    seen, cursor = [], None
    for _ in range(5):
        params = {"limit": 2} | ({"cursor": cursor} if cursor else {})
        page = (
            await client.get(
                f"/api/v1/conversations/{threads[1]}/messages", headers=bob.headers, params=params
            )
        ).json()
        seen += [m["id"] for m in page["items"]]
        cursor = page["next_cursor"]
        if not cursor:
            break
    assert len(seen) == 5 and seen == sorted(seen, reverse=True)
    bad = await client.get(
        f"/api/v1/conversations/{threads[1]}/messages",
        headers=bob.headers,
        params={"cursor": "junk"},
    )
    assert bad.status_code == 400


async def test_sending_a_message_queues_an_event_for_the_worker(client, alice, bob, staff):
    listing = await publish_listing(client, alice, staff)
    await inquire(client, bob, listing)
    async with get_sessionmaker()() as session:
        topics = list(await session.scalars(select(OutboxEvent.topic)))
    assert "message.created" in topics
