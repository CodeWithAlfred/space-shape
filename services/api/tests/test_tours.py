import uuid

import pytest
from sqlalchemy import update

from conftest import Person, listing_payload, place_id
from space_shape_api.config import get_settings
from space_shape_api.db import get_sessionmaker
from space_shape_api.modules.tours.models import TourProvider

MATTERPORT = "https://my.matterport.com/show/?m=SxQL3iGyoDo"
YOUTUBE = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"


async def new_listing(client, who: Person) -> str:
    place = await place_id(client)
    response = await client.post(
        "/api/v1/listings", headers=who.headers, json=listing_payload(place)
    )
    return response.json()["id"]


async def add(client, who: Person, listing_id: str, url: str, kind: str = "tour_3d", **extra):
    return await client.post(
        f"/api/v1/listings/{listing_id}/tours",
        headers=who.headers,
        json={"url": url, "kind": kind} | extra,
    )


async def test_providers_are_listed_so_apps_can_build_their_embed_allowlist(client):
    providers = (await client.get("/api/v1/tour-providers")).json()
    assert {p["key"] for p in providers} == {"matterport", "vimeo", "youtube"}
    assert "id_pattern" not in providers[0] and "embed_template" not in providers[0]


async def test_embed_addresses_are_rebuilt_from_our_template(client, alice: Person):
    listing_id = await new_listing(client, alice)
    cases = [
        (MATTERPORT, "tour_3d", "https://my.matterport.com/show/?m=SxQL3iGyoDo"),
        (YOUTUBE, "video", "https://www.youtube-nocookie.com/embed/dQw4w9WgXcQ"),
        (
            "https://youtu.be/dQw4w9WgXcQ?t=5",
            "video",
            "https://www.youtube-nocookie.com/embed/dQw4w9WgXcQ",
        ),
        ("https://vimeo.com/76979871", "video", "https://player.vimeo.com/video/76979871"),
    ]
    for url, kind, expected in cases:
        response = await add(client, alice, listing_id, url, kind, title="Walkthrough")
        assert response.status_code == 201, (url, response.text)
        assert response.json()["embed_url"] == expected
        assert response.json()["source_url"] == url


@pytest.mark.parametrize(
    "url",
    [
        "http://my.matterport.com/show/?m=SxQL3iGyoDo",  # not https
        "https://user:secret@my.matterport.com/show/?m=SxQL3iGyoDo",  # credentials in the link
        "https://my.matterport.com:8443/show/?m=SxQL3iGyoDo",  # unusual port
        "https://matterport.com.evil.example/show/?m=SxQL3iGyoDo",  # look-alike host
        "https://evilmatterport.com/show/?m=SxQL3iGyoDo",
        "https://example.com/tour",  # unapproved site
        "javascript:alert(document.cookie)",
        "data:text/html;base64,PHNjcmlwdD5hbGVydCgxKTwvc2NyaXB0Pg==",
        "https://my.matterport.com/show/",  # approved host, but no tour id
        "https://my.matterport.com/show/?m=a%22%3E%3Cscript%3E",  # id with unsafe characters
    ],
)
async def test_unsafe_or_unapproved_links_are_refused(client, alice: Person, url: str):
    listing_id = await new_listing(client, alice)
    response = await add(client, alice, listing_id, url)
    assert response.status_code == 422, (url, response.text)


async def test_a_provider_only_serves_the_kinds_it_supports(client, alice: Person):
    listing_id = await new_listing(client, alice)
    wrong = await add(client, alice, listing_id, MATTERPORT, "video")
    assert wrong.json()["error"]["code"] == "unsupported_tour_provider"
    too_long = await add(client, alice, listing_id, MATTERPORT + "&x=" + "a" * 600)
    assert too_long.status_code == 422


async def test_disabled_providers_are_refused(client, alice: Person):
    async with get_sessionmaker()() as session:
        await session.execute(
            update(TourProvider).where(TourProvider.key == "matterport").values(enabled=False)
        )
        await session.commit()
    listing_id = await new_listing(client, alice)
    assert (await add(client, alice, listing_id, MATTERPORT)).status_code == 422
    keys = {p["key"] for p in (await client.get("/api/v1/tour-providers")).json()}
    assert "matterport" not in keys


async def test_only_managers_change_tours_and_drafts_stay_private(
    client, alice: Person, bob: Person
):
    listing_id = await new_listing(client, alice)
    created = (await add(client, alice, listing_id, MATTERPORT)).json()

    assert (await add(client, bob, listing_id, MATTERPORT)).status_code == 404
    url = f"/api/v1/listings/{listing_id}/tours"
    assert (await client.get(url)).status_code == 404  # a draft listing is not public
    assert (await client.get(url, headers=bob.headers)).status_code == 404
    assert len((await client.get(url, headers=alice.headers)).json()) == 1
    assert (await client.delete(f"{url}/{created['id']}", headers=bob.headers)).status_code == 404
    assert (await client.delete(f"{url}/{uuid.uuid4()}", headers=alice.headers)).status_code == 404
    assert (await client.delete(f"{url}/{created['id']}", headers=alice.headers)).status_code == 204
    assert (await client.get(url, headers=alice.headers)).json() == []


async def test_listing_detail_includes_tours_and_the_per_listing_limit_applies(
    client, alice: Person, monkeypatch
):
    listing_id = await new_listing(client, alice)
    monkeypatch.setattr(get_settings(), "tour_max_per_listing", 1)
    assert (await add(client, alice, listing_id, MATTERPORT)).status_code == 201
    over = await add(client, alice, listing_id, YOUTUBE, "video")
    assert over.json()["error"]["code"] == "too_many_tours"

    detail = (await client.get(f"/api/v1/listings/{listing_id}", headers=alice.headers)).json()
    assert [t["provider"] for t in detail["tours"]] == ["matterport"]
    assert (
        await client.post(f"/api/v1/listings/{listing_id}/tours", json={"url": MATTERPORT})
    ).status_code == 401
