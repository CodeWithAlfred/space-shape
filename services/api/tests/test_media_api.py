import uuid

from sqlalchemy import select, update

from conftest import Person, listing_payload, make_image, place_id, upload_image
from space_shape_api.config import get_settings
from space_shape_api.db import get_sessionmaker
from space_shape_api.modules.media.models import ListingMedia
from space_shape_api.modules.media.storage import get_storage
from space_shape_api.modules.reference.models import Market
from space_shape_api.outbox import OutboxEvent
from space_shape_api.worker import run_once


async def new_listing(client, who: Person, **overrides) -> str:
    place = await place_id(client)
    response = await client.post(
        "/api/v1/listings", headers=who.headers, json=listing_payload(place, **overrides)
    )
    assert response.status_code == 201, response.text
    return response.json()["id"]


async def go_live(client, owner: Person, staff: Person, listing_id: str) -> None:
    submitted = await client.post(f"/api/v1/listings/{listing_id}/submit", headers=owner.headers)
    assert submitted.status_code == 200, submitted.text
    if submitted.json()["status"] == "in_review":
        await client.post(
            f"/api/v1/admin/listings/{listing_id}/decision",
            headers=staff.headers,
            json={"decision": "approve"},
        )


async def media_row(media_id: str) -> ListingMedia:
    async with get_sessionmaker()() as session:
        row = await session.get(ListingMedia, uuid.UUID(media_id))
        assert row is not None
        return row


async def photo(client, who: Person, listing_id: str, seed: int = 1) -> dict:
    uploaded = await upload_image(client, who, listing_id, make_image(seed))
    await run_once()
    listed = await client.get(f"/api/v1/listings/{listing_id}/media", headers=who.headers)
    return next(i for i in listed.json() if i["id"] == uploaded["id"])


async def test_upload_flow_end_to_end(client, alice: Person):
    listing_id = await new_listing(client, alice)
    uploaded = await upload_image(client, alice, listing_id, make_image(1))
    assert uploaded["status"] == "uploaded"  # waiting for the worker

    assert await run_once() == 1
    image = await photo_by_id(client, alice, listing_id, uploaded["id"])
    assert image["status"] == "ready"
    assert (image["width"], image["height"]) == (800, 600)
    assert set(image["variants"]) == {"thumb", "medium", "large"}
    assert image["variants"]["thumb"]["width"] == 320
    assert image["flags"] == {} and image["rejection_reason"] is None

    storage = get_storage()
    row = await media_row(uploaded["id"])
    for variant in row.variants.values():
        assert await storage.head(variant["key"]) is not None
        assert variant["key"].startswith("public/")
    assert row.original_key.startswith("private/")

    served = await client.get(image["variants"]["thumb"]["url"])
    assert served.status_code == 200 and served.headers["content-type"] == "image/webp"
    private = await client.get(f"/_dev/media/{row.original_key}")
    assert private.status_code == 404  # originals are never served


async def photo_by_id(client, who: Person, listing_id: str, media_id: str) -> dict:
    listed = await client.get(f"/api/v1/listings/{listing_id}/media", headers=who.headers)
    return next(i for i in listed.json() if i["id"] == media_id)


async def test_public_sees_only_ready_images_and_no_private_fields(
    client, alice: Person, staff: Person
):
    listing_id = await new_listing(client, alice)
    ready = await photo(client, alice, listing_id, 1)
    await upload_image(client, alice, listing_id, make_image(2))  # still waiting for the worker
    assert (await client.get(f"/api/v1/listings/{listing_id}/media")).status_code == 404  # draft

    await go_live(client, alice, staff, listing_id)
    public = (await client.get(f"/api/v1/listings/{listing_id}/media")).json()
    assert [i["id"] for i in public] == [ready["id"]]
    assert public[0]["filename"] is None and public[0]["flags"] is None
    assert public[0]["rejection_reason"] is None

    mine = (await client.get(f"/api/v1/listings/{listing_id}/media", headers=alice.headers)).json()
    assert len(mine) == 2 and mine[0]["filename"] == "photo.jpg"


async def test_cover_image_appears_on_detail_and_search_results(
    client, alice: Person, staff: Person
):
    listing_id = await new_listing(client, alice)
    image = await photo(client, alice, listing_id, 1)
    await go_live(client, alice, staff, listing_id)

    detail = (await client.get(f"/api/v1/listings/{listing_id}")).json()
    assert detail["cover_url"] == image["variants"]["medium"]["url"]
    assert [i["id"] for i in detail["media"]] == [image["id"]]

    found = (await client.get("/api/v1/search/listings", params={"country": "KE"})).json()
    assert found["items"][0]["cover_url"] == image["variants"]["medium"]["url"]

    mine = (await client.get("/api/v1/listings/mine", headers=alice.headers)).json()
    assert mine[0]["cover_url"] == image["variants"]["medium"]["url"]


async def test_only_managers_can_touch_media(client, alice: Person, bob: Person):
    listing_id = await new_listing(client, alice)
    image = await photo(client, alice, listing_id, 1)
    base = f"/api/v1/listings/{listing_id}/media"
    body = {"files": [{"filename": "a.jpg", "content_type": "image/jpeg", "size_bytes": 10}]}

    assert (await client.post(f"{base}/uploads", json=body)).status_code == 401
    assert (await client.post(f"{base}/uploads", headers=bob.headers, json=body)).status_code == 404
    assert (
        await client.post(f"{base}/{image['id']}/complete", headers=bob.headers)
    ).status_code == 404
    assert (
        await client.put(f"{base}/order", headers=bob.headers, json={"ids": [image["id"]]})
    ).status_code == 404
    patch = await client.patch(
        f"{base}/{image['id']}", headers=bob.headers, json={"alt_text": {"en": "x"}}
    )
    assert patch.status_code == 404
    assert (await client.delete(f"{base}/{image['id']}", headers=bob.headers)).status_code == 404
    assert (await client.get(base, headers=bob.headers)).status_code == 404  # draft is private


async def test_upload_requests_are_validated(client, alice: Person, monkeypatch):
    listing_id = await new_listing(client, alice)
    url = f"/api/v1/listings/{listing_id}/media/uploads"

    def body(**file):
        return {"files": [{"filename": "a", "content_type": "image/jpeg", "size_bytes": 10} | file]}

    gif = await client.post(url, headers=alice.headers, json=body(content_type="image/gif"))
    assert gif.json()["error"]["code"] == "unsupported_file_type"
    huge = await client.post(url, headers=alice.headers, json=body(size_bytes=10**9))
    assert huge.json()["error"]["code"] == "file_too_large"
    empty = await client.post(url, headers=alice.headers, json=body(size_bytes=0))
    assert empty.status_code == 422
    extra = await client.post(url, headers=alice.headers, json=body(key="private/other"))
    assert extra.status_code == 422  # clients cannot choose storage keys

    settings = get_settings()
    monkeypatch.setattr(settings, "media_max_per_kind", {**settings.media_max_per_kind, "photo": 1})
    assert (await client.post(url, headers=alice.headers, json=body())).status_code == 201
    over = await client.post(url, headers=alice.headers, json=body())
    assert over.json()["error"]["code"] == "too_many_files"


async def test_closed_listings_cannot_take_new_images(client, alice: Person, staff: Person):
    listing_id = await new_listing(client, alice)
    await go_live(client, alice, staff, listing_id)
    await client.post(
        f"/api/v1/listings/{listing_id}/status", headers=alice.headers, json={"to": "closed"}
    )
    response = await client.post(
        f"/api/v1/listings/{listing_id}/media/uploads",
        headers=alice.headers,
        json={"files": [{"filename": "a.jpg", "content_type": "image/jpeg", "size_bytes": 10}]},
    )
    assert response.status_code == 409


async def test_completing_before_uploading_and_twice(client, alice: Person):
    listing_id = await new_listing(client, alice)
    slot = await upload_image(client, alice, listing_id, make_image(1), complete=False)
    base = f"/api/v1/listings/{listing_id}/media/{slot['media_id']}/complete"
    assert (await client.post(base, headers=alice.headers)).status_code == 200
    assert (await client.post(base, headers=alice.headers)).status_code == 200  # harmless repeat
    events = await outbox_topics()
    assert events.count("media.uploaded") == 1

    other = await client.post(
        f"/api/v1/listings/{listing_id}/media/uploads",
        headers=alice.headers,
        json={"files": [{"filename": "b.jpg", "content_type": "image/jpeg", "size_bytes": 10}]},
    )
    missing = other.json()["items"][0]["media_id"]
    early = await client.post(
        f"/api/v1/listings/{listing_id}/media/{missing}/complete", headers=alice.headers
    )
    assert early.status_code == 409 and early.json()["error"]["code"] == "upload_missing"


async def outbox_topics() -> list[str]:
    async with get_sessionmaker()() as session:
        return list(await session.scalars(select(OutboxEvent.topic).order_by(OutboxEvent.id)))


async def test_a_file_that_differs_from_what_was_declared_is_rejected_and_removed(
    client, alice: Person
):
    listing_id = await new_listing(client, alice)
    slot = await upload_image(client, alice, listing_id, make_image(1), complete=False)
    row = await media_row(slot["media_id"])
    storage = get_storage()
    await storage.put(
        row.original_key, b"much shorter than declared", "image/jpeg"
    )  # as if S3 allowed it

    done = await client.post(
        f"/api/v1/listings/{listing_id}/media/{slot['media_id']}/complete", headers=alice.headers
    )
    assert done.json()["status"] == "rejected"
    assert done.json()["rejection_reason"] == "upload_mismatch"
    assert await storage.head(row.original_key) is None
    assert "media.uploaded" not in await outbox_topics()


async def test_files_that_are_not_images_are_rejected_by_the_worker(
    client, alice: Person, staff: Person
):
    listing_id = await new_listing(client, alice)
    fake = b"<html>definitely not a jpeg</html>" * 20
    uploaded = await upload_image(client, alice, listing_id, fake)
    await run_once()
    image = await photo_by_id(client, alice, listing_id, uploaded["id"])
    assert image["status"] == "rejected" and image["rejection_reason"] == "not_a_valid_image"
    assert image["variants"] == {}

    await go_live(client, alice, staff, listing_id)
    assert (await client.get(f"/api/v1/listings/{listing_id}/media")).json() == []
    assert "media.rejected" in await outbox_topics()


async def test_duplicates_are_flagged_across_listings_and_rejected_within_one(
    client, alice: Person, bob: Person
):
    first = await new_listing(client, alice)
    second = await new_listing(client, bob)
    same = make_image(42)

    await upload_image(client, alice, first, same)
    await run_once()
    copied = await upload_image(client, bob, second, same)
    await run_once()
    flagged = await photo_by_id(client, bob, second, copied["id"])
    assert flagged["status"] == "ready"  # flagged for review, not blocked
    assert flagged["flags"]["duplicate_of_listings"] == [first]
    assert "media.duplicate_suspected" in await outbox_topics()

    again = await upload_image(client, alice, first, same)
    await run_once()
    repeat = await photo_by_id(client, alice, first, again["id"])
    assert repeat["status"] == "rejected" and repeat["rejection_reason"] == "duplicate_in_listing"

    different = await upload_image(client, bob, second, make_image(7))
    await run_once()
    assert (await photo_by_id(client, bob, second, different["id"]))["flags"] == {}


async def test_dev_upload_links_cannot_be_tampered_with(client, alice: Person):
    listing_id = await new_listing(client, alice)
    data = make_image(1)
    slot = await upload_image(client, alice, listing_id, data, complete=False)
    url, headers = slot["upload"]["url"], slot["upload"]["headers"]

    bad_sig = url.replace("sig=", "sig=0")
    assert (await client.put(bad_sig, content=data, headers=headers)).status_code == 403
    wrong_type = await client.put(url, content=data, headers={"Content-Type": "image/png"})
    assert wrong_type.status_code == 422
    wrong_size = await client.put(url, content=data + b"extra", headers=headers)
    assert wrong_size.status_code == 422
    other_key = url.replace(slot["media_id"], str(uuid.uuid4()))
    assert (await client.put(other_key, content=data, headers=headers)).status_code == 403
    assert (await client.put(url, content=data, headers=headers)).status_code == 204


async def test_alt_text_ordering_and_deletion(client, alice: Person):
    listing_id = await new_listing(client, alice)
    one = await photo(client, alice, listing_id, 1)
    two = await photo(client, alice, listing_id, 2)
    base = f"/api/v1/listings/{listing_id}/media"

    alt = await client.patch(
        f"{base}/{one['id']}",
        headers=alice.headers,
        json={"alt_text": {"en": "Sunny living room", "sw": " "}},
    )
    assert alt.json()["alt_text"] == {"en": "Sunny living room"}
    bad_locale = await client.patch(
        f"{base}/{one['id']}", headers=alice.headers, json={"alt_text": {"EN US": "x"}}
    )
    assert bad_locale.status_code == 422

    order = await client.put(
        f"{base}/order", headers=alice.headers, json={"ids": [two["id"], one["id"]]}
    )
    assert order.status_code == 204
    listed = (await client.get(base, headers=alice.headers)).json()
    assert [i["id"] for i in listed] == [two["id"], one["id"]]
    partial = await client.put(f"{base}/order", headers=alice.headers, json={"ids": [one["id"]]})
    assert partial.json()["error"]["code"] == "invalid_order"

    row = await media_row(one["id"])
    deleted = await client.delete(f"{base}/{one['id']}", headers=alice.headers)
    assert deleted.status_code == 204
    storage = get_storage()
    assert await storage.head(row.original_key) is None
    for variant in row.variants.values():
        assert await storage.head(variant["key"]) is None
    assert [i["id"] for i in (await client.get(base, headers=alice.headers)).json()] == [two["id"]]


async def test_markets_can_require_a_photo_before_review(client, alice: Person):
    async with get_sessionmaker()() as session:
        await session.execute(
            update(Market)
            .where(Market.country_code == "KE")
            .values(config={"required_listing_fields": ["title", "price", "place", "photo"]})
        )
        await session.commit()

    listing_id = await new_listing(client, alice)
    blocked = await client.post(f"/api/v1/listings/{listing_id}/submit", headers=alice.headers)
    assert blocked.status_code == 422 and blocked.json()["error"]["details"] == ["photo"]

    await upload_image(client, alice, listing_id, make_image(1))  # uploaded, but not processed yet
    still = await client.post(f"/api/v1/listings/{listing_id}/submit", headers=alice.headers)
    assert still.status_code == 422

    await run_once()
    ok = await client.post(f"/api/v1/listings/{listing_id}/submit", headers=alice.headers)
    assert ok.status_code == 200 and ok.json()["status"] == "in_review"


async def test_the_worker_retries_failures_then_parks_the_event():
    calls = []

    async def always_fails(session, payload):
        calls.append(payload)
        raise RuntimeError("boom")

    async with get_sessionmaker()() as session:
        session.add(OutboxEvent(topic="test.fail", payload={"n": 1}))
        await session.commit()

    attempts = get_settings().outbox_max_attempts
    for _ in range(attempts):
        assert await run_once({"test.fail": always_fails}) == 1
    assert await run_once({"test.fail": always_fails}) == 0  # parked: no more retries
    assert len(calls) == attempts

    async with get_sessionmaker()() as session:
        event = await session.scalar(select(OutboxEvent).where(OutboxEvent.topic == "test.fail"))
        assert event.attempts == attempts and event.failed_at is not None
        assert event.processed_at is None and "boom" in event.last_error


async def test_the_worker_ignores_topics_it_does_not_handle():
    async with get_sessionmaker()() as session:
        session.add(OutboxEvent(topic="something.else", payload={}))
        await session.commit()
    assert await run_once() == 0


def test_a_standalone_worker_process_knows_every_table():
    """The worker runs outside the web app, so it must load all models by itself."""
    import subprocess
    import sys

    code = (
        "import space_shape_api.worker; from space_shape_api.db import Base; "
        "assert {'listings', 'listing_media', 'outbox_events'} <= set(Base.metadata.tables)"
    )
    result = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
