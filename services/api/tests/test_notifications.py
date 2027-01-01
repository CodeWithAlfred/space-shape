from conftest import Person, publish_listing
from space_shape_api.worker import run_once


async def inquire(client, who: Person, listing_id: str, body: str):
    response = await client.post(
        f"/api/v1/listings/{listing_id}/inquiries", headers=who.headers, json={"body": body}
    )
    assert response.status_code == 201, response.text
    return response.json()["conversation_id"]


async def feed(client, who: Person, **params):
    return (await client.get("/api/v1/notifications", headers=who.headers, params=params)).json()


async def test_the_recipient_is_notified_and_the_sender_is_not(client, alice, bob, staff):
    listing = await publish_listing(client, alice, staff)
    await client.get("/api/v1/me", headers=bob.headers)
    thread = await inquire(client, bob, listing, "Hello there")
    await run_once()

    owner = await feed(client, alice)
    assert owner["unread_count"] == 1
    note = owner["items"][0]
    assert note["kind"] == "message.new" and note["read_at"] is None
    assert note["payload"]["conversation_id"] == thread
    assert note["payload"]["preview"] == "Hello there" and note["payload"]["count"] == 1
    assert (await feed(client, bob))["items"] == []


async def test_messages_in_one_thread_share_one_notification(client, alice, bob, staff):
    listing = await publish_listing(client, alice, staff)
    thread = await inquire(client, bob, listing, "first")
    for text in ("second", "third"):
        await client.post(
            f"/api/v1/conversations/{thread}/messages", headers=bob.headers, json={"body": text}
        )
    await run_once()
    items = (await feed(client, alice))["items"]
    assert len(items) == 1 and items[0]["payload"]["count"] == 3
    assert items[0]["payload"]["preview"] == "third"

    await client.post("/api/v1/notifications/read", headers=alice.headers, json={"all": True})
    await client.post(
        f"/api/v1/conversations/{thread}/messages", headers=bob.headers, json={"body": "fourth"}
    )
    await run_once()
    after = await feed(client, alice)
    assert after["unread_count"] == 1
    assert [n["payload"]["count"] for n in after["items"]] == [
        1,
        3,
    ]  # new one first, old one stays read


async def test_people_who_blocked_the_sender_are_not_notified(client, alice, bob, staff):
    listing = await publish_listing(client, alice, staff)
    await inquire(client, bob, listing, "spam spam")
    await client.post("/api/v1/blocks", headers=alice.headers, json={"user_id": str(bob.id)})
    await run_once()
    assert (await feed(client, alice))["items"] == []


async def test_reading_notifications(client, alice, bob, staff):
    first = await publish_listing(client, alice, staff, title="First rental home")
    second = await publish_listing(client, alice, staff, title="Second rental home")
    await inquire(client, bob, first, "one")
    await inquire(client, bob, second, "two")
    await run_once()

    page = await feed(client, alice, limit=1)
    assert len(page["items"]) == 1 and page["next_cursor"] and page["unread_count"] == 2
    older = await feed(client, alice, limit=1, cursor=page["next_cursor"])
    assert older["items"][0]["id"] < page["items"][0]["id"] and older["next_cursor"] is None

    marked = await client.post(
        "/api/v1/notifications/read", headers=alice.headers, json={"ids": [page["items"][0]["id"]]}
    )
    assert marked.status_code == 204
    assert (await feed(client, alice))["unread_count"] == 1

    # someone else's ids are ignored, and the request must name ids or say all
    await client.post(
        "/api/v1/notifications/read", headers=bob.headers, json={"ids": [older["items"][0]["id"]]}
    )
    assert (await feed(client, alice))["unread_count"] == 1
    for body in ({}, {"ids": [1], "all": True}, {"ids": []}):
        assert (
            await client.post("/api/v1/notifications/read", headers=alice.headers, json=body)
        ).status_code == 422
    assert (await client.get("/api/v1/notifications")).status_code == 401
