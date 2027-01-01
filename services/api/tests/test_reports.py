import uuid

from conftest import Person, listing_payload, place_id, publish_listing

API = "/api/v1/reports"


async def report(
    client, who: Person, target_type: str, target_id: str, reason: str = "scam", **extra
):
    return await client.post(
        API,
        headers=who.headers,
        json={"target_type": target_type, "target_id": target_id, "reason": reason} | extra,
    )


async def test_people_can_report_listings_users_and_messages_they_can_see(
    client, alice, bob, staff
):
    listing = await publish_listing(client, alice, staff)
    inquiry = await client.post(
        f"/api/v1/listings/{listing}/inquiries",
        headers=bob.headers,
        json={"body": "pay me outside the app"},
    )
    message_id = str(inquiry.json()["message"]["id"])

    assert (
        await report(client, bob, "listing", listing, details="Photos look stolen")
    ).status_code == 201
    assert (await report(client, alice, "user", str(bob.id), "harassment")).status_code == 201
    made = await report(client, alice, "message", message_id, "scam")
    assert (
        made.status_code == 201
        and made.json()["status"] == "open"
        and made.json()["target_id"] == message_id
    )

    again = await report(client, alice, "message", message_id, "spam")
    assert again.status_code == 409 and again.json()["error"]["code"] == "already_reported"


async def test_reports_must_point_at_something_the_reporter_can_see(client, alice, bob, staff):
    draft = (
        await client.post(
            "/api/v1/listings", headers=alice.headers, json=listing_payload(await place_id(client))
        )
    ).json()["id"]
    assert (await report(client, bob, "listing", draft)).status_code == 404
    assert (await report(client, bob, "listing", str(uuid.uuid4()))).status_code == 404
    assert (await report(client, bob, "user", str(uuid.uuid4()))).status_code == 404

    listing = await publish_listing(client, alice, staff)
    thread = await client.post(
        f"/api/v1/listings/{listing}/inquiries", headers=bob.headers, json={"body": "private chat"}
    )
    message_id = str(thread.json()["message"]["id"])
    stranger = Person()
    assert (await report(client, stranger, "message", message_id)).status_code == 404

    assert (await report(client, alice, "listing", listing)).status_code == 422  # own content
    assert (await report(client, bob, "user", str(bob.id))).status_code == 422
    assert (await report(client, bob, "message", message_id)).status_code == 422  # own message
    assert (await report(client, bob, "listing", "not-a-uuid")).status_code == 422
    assert (await report(client, bob, "listing", listing, reason="annoying")).status_code == 422
    assert (
        await client.post(API, json={"target_type": "user", "target_id": "x", "reason": "spam"})
    ).status_code == 401


async def test_staff_review_and_resolve_reports(client, alice, bob, staff):
    listing = await publish_listing(client, alice, staff)
    made = (await report(client, bob, "listing", listing, "misleading")).json()

    assert (await client.get("/api/v1/admin/reports", headers=bob.headers)).status_code == 403
    queue = (await client.get("/api/v1/admin/reports", headers=staff.headers)).json()
    assert [r["id"] for r in queue] == [made["id"]]

    url = f"/api/v1/admin/reports/{made['id']}/resolve"
    assert (
        await client.post(url, headers=bob.headers, json={"status": "resolved"})
    ).status_code == 403
    assert (
        await client.post(url, headers=staff.headers, json={"status": "banned"})
    ).status_code == 422
    done = await client.post(
        url,
        headers=staff.headers,
        json={"status": "dismissed", "note": "Photos are the owner's own"},
    )
    assert done.json()["status"] == "dismissed" and done.json()["resolved_at"] is not None
    assert (
        await client.post(url, headers=staff.headers, json={"status": "resolved"})
    ).status_code == 409

    assert (await client.get("/api/v1/admin/reports", headers=staff.headers)).json() == []
    closed = (
        await client.get(
            "/api/v1/admin/reports", headers=staff.headers, params={"status": "dismissed"}
        )
    ).json()
    assert [r["id"] for r in closed] == [made["id"]]
    assert (
        await client.post(
            f"/api/v1/admin/reports/{uuid.uuid4()}/resolve",
            headers=staff.headers,
            json={"status": "resolved"},
        )
    ).status_code == 404
