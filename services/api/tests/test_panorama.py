import uuid
from io import BytesIO

import pytest
from PIL import Image

from conftest import Person, listing_payload, make_image, make_panorama, place_id, upload_image
from space_shape_api.config import get_settings
from space_shape_api.modules.media import imaging
from space_shape_api.worker import run_once

PANO = {"max_pixels": 100_000_000, "variants": {"preview": 1024, "standard": 4096, "high": 8192}}


def test_panoramas_keep_their_two_to_one_shape_and_never_enlarge():
    result = imaging.process_panorama(
        make_panorama(1, (2048, 1024)), "image/jpeg", aspect_tolerance=0.1, **PANO
    )
    sizes = {v.name: (v.width, v.height) for v in result.variants}
    assert sizes == {"preview": (1024, 512), "standard": (2048, 1024), "high": (2048, 1024)}
    for variant in result.variants:
        assert Image.open(BytesIO(variant.data)).format == "WEBP"


def test_panoramas_lose_their_metadata_too():
    original = Image.open(BytesIO(make_panorama(2)))
    exif = Image.Exif()
    exif[0x8825] = {1: "S", 2: (1.0, 17.0, 12.0), 3: "E", 4: (36.0, 49.0, 5.0)}
    buffer = BytesIO()
    original.save(buffer, "JPEG", exif=exif)
    for variant in imaging.process_panorama(
        buffer.getvalue(), "image/jpeg", aspect_tolerance=0.1, **PANO
    ).variants:
        assert len(Image.open(BytesIO(variant.data)).getexif()) == 0


@pytest.mark.parametrize("size", [(1600, 1200), (1200, 1200), (3000, 1000)])
def test_flat_photos_are_not_accepted_as_panoramas(size):
    with pytest.raises(imaging.ImageRejected) as caught:
        imaging.process_panorama(make_image(3, size), "image/jpeg", aspect_tolerance=0.1, **PANO)
    assert caught.value.reason == "not_equirectangular"


async def new_listing(client, who: Person) -> str:
    place = await place_id(client)
    response = await client.post(
        "/api/v1/listings", headers=who.headers, json=listing_payload(place)
    )
    return response.json()["id"]


async def pano(client, who: Person, listing_id: str, seed: int, label: str | None = None) -> dict:
    uploaded = await upload_image(
        client, who, listing_id, make_panorama(seed), kind="panorama", filename=f"room{seed}.jpg"
    )
    await run_once()
    base = f"/api/v1/listings/{listing_id}/media"
    if label:
        await client.patch(f"{base}/{uploaded['id']}", headers=who.headers, json={"label": label})
    listed = (await client.get(base, headers=who.headers)).json()
    return next(m for m in listed if m["id"] == uploaded["id"])


async def test_panoramas_are_processed_and_never_used_as_the_cover(client, alice: Person):
    listing_id = await new_listing(client, alice)
    room = await pano(client, alice, listing_id, 1, "Living room")
    assert (
        room["kind"] == "panorama" and room["status"] == "ready" and room["label"] == "Living room"
    )
    assert set(room["variants"]) == {"preview", "standard", "high"}
    assert room["variants"]["preview"]["content_type"] == "image/webp"
    detail = (await client.get(f"/api/v1/listings/{listing_id}", headers=alice.headers)).json()
    assert detail["cover_url"] is None


async def test_a_flat_picture_uploaded_as_a_panorama_is_rejected(client, alice: Person):
    listing_id = await new_listing(client, alice)
    uploaded = await upload_image(
        client, alice, listing_id, make_image(4, (1600, 1200)), kind="panorama"
    )
    await run_once()
    listed = (
        await client.get(f"/api/v1/listings/{listing_id}/media", headers=alice.headers)
    ).json()
    item = next(m for m in listed if m["id"] == uploaded["id"])
    assert item["status"] == "rejected" and item["rejection_reason"] == "not_equirectangular"


async def test_panoramas_may_be_larger_than_photos(client, alice: Person):
    listing_id = await new_listing(client, alice)
    url = f"/api/v1/listings/{listing_id}/media/uploads"
    size = 20 * 1024 * 1024
    spec = {"filename": "big.jpg", "content_type": "image/jpeg", "size_bytes": size}
    assert (
        await client.post(url, headers=alice.headers, json={"files": [spec | {"kind": "panorama"}]})
    ).status_code == 201
    photo = await client.post(url, headers=alice.headers, json={"files": [spec]})
    assert photo.json()["error"]["code"] == "file_too_large"


async def test_hotspots_link_rooms_and_are_validated(client, alice: Person, bob: Person):
    listing_id = await new_listing(client, alice)
    other_listing = await new_listing(client, bob)
    hall = await pano(client, alice, listing_id, 1, "Hall")
    lounge = await pano(client, alice, listing_id, 2, "Lounge")
    elsewhere = await pano(client, bob, other_listing, 3)
    flat = await upload_image(client, alice, listing_id, make_image(9))
    base = f"/api/v1/listings/{listing_id}/media"

    def link(target: str, **extra):
        return {
            "yaw": 45.5,
            "pitch": -5,
            "target_media_id": target,
            "label": "Go to the lounge",
        } | extra

    ok = await client.put(
        f"{base}/{hall['id']}/hotspots",
        headers=alice.headers,
        json={"hotspots": [link(lounge["id"])]},
    )
    assert ok.status_code == 200 and ok.json()["hotspots"][0]["target_media_id"] == lounge["id"]

    for bad_target in (hall["id"], elsewhere["id"], flat["id"], str(uuid.uuid4())):
        bad = await client.put(
            f"{base}/{hall['id']}/hotspots",
            headers=alice.headers,
            json={"hotspots": [link(bad_target)]},
        )
        assert bad.status_code == 422, bad_target
    for field in ({"yaw": 181}, {"pitch": 91}, {"url": "https://x"}):
        invalid = await client.put(
            f"{base}/{hall['id']}/hotspots",
            headers=alice.headers,
            json={"hotspots": [link(lounge["id"], **field)]},
        )
        assert invalid.status_code == 422, field
    on_photo = await client.put(
        f"{base}/{flat['id']}/hotspots", headers=alice.headers, json={"hotspots": []}
    )
    assert on_photo.json()["error"]["code"] == "not_a_panorama"
    stranger = await client.put(
        f"{base}/{hall['id']}/hotspots", headers=bob.headers, json={"hotspots": []}
    )
    assert stranger.status_code == 404

    settings = get_settings()
    many = [link(lounge["id"], yaw=i) for i in range(settings.panorama_max_hotspots + 1)]
    too_many = await client.put(
        f"{base}/{hall['id']}/hotspots", headers=alice.headers, json={"hotspots": many}
    )
    assert too_many.json()["error"]["code"] == "too_many_hotspots"


async def test_public_visitors_only_get_links_to_rooms_that_are_ready(
    client, alice: Person, staff: Person
):
    listing_id = await new_listing(client, alice)
    hall = await pano(client, alice, listing_id, 1, "Hall")
    lounge = await pano(client, alice, listing_id, 2, "Lounge")
    base = f"/api/v1/listings/{listing_id}/media"
    await client.put(
        f"{base}/{hall['id']}/hotspots",
        headers=alice.headers,
        json={"hotspots": [{"yaw": 10, "pitch": 0, "target_media_id": lounge["id"]}]},
    )
    pending = await upload_image(
        client, alice, listing_id, make_panorama(5), kind="panorama"
    )  # not processed yet
    await client.put(
        f"{base}/{hall['id']}/hotspots",
        headers=alice.headers,
        json={
            "hotspots": [
                {"yaw": 10, "pitch": 0, "target_media_id": lounge["id"]},
                {"yaw": 90, "pitch": 0, "target_media_id": pending["id"]},
            ]
        },
    )

    await client.post(f"/api/v1/listings/{listing_id}/submit", headers=alice.headers)
    await client.post(
        f"/api/v1/admin/listings/{listing_id}/decision",
        headers=staff.headers,
        json={"decision": "approve"},
    )

    public = {m["id"]: m for m in (await client.get(base)).json()}
    assert [h["target_media_id"] for h in public[hall["id"]]["hotspots"]] == [lounge["id"]]
    mine = {m["id"]: m for m in (await client.get(base, headers=alice.headers)).json()}
    assert len(mine[hall["id"]]["hotspots"]) == 2


async def test_deleting_a_room_removes_links_that_pointed_to_it(client, alice: Person):
    listing_id = await new_listing(client, alice)
    hall = await pano(client, alice, listing_id, 1)
    lounge = await pano(client, alice, listing_id, 2)
    base = f"/api/v1/listings/{listing_id}/media"
    await client.put(
        f"{base}/{hall['id']}/hotspots",
        headers=alice.headers,
        json={"hotspots": [{"yaw": 0, "pitch": 0, "target_media_id": lounge["id"]}]},
    )
    assert (await client.delete(f"{base}/{lounge['id']}", headers=alice.headers)).status_code == 204
    left = (await client.get(base, headers=alice.headers)).json()
    assert left[0]["id"] == hall["id"] and left[0]["hotspots"] == []
