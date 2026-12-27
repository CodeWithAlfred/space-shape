import uuid

from conftest import Person, listing_payload, place_id


async def create(client, who: Person, **overrides):
    place = await place_id(client)
    response = await client.post(
        "/api/v1/listings", headers=who.headers, json=listing_payload(place, **overrides)
    )
    assert response.status_code == 201, response.text
    return response.json()


async def approve(client, staff: Person, listing_id: str):
    return await client.post(
        f"/api/v1/admin/listings/{listing_id}/decision",
        headers=staff.headers,
        json={"decision": "approve"},
    )


async def test_creating_requires_sign_in(client):
    response = await client.post("/api/v1/listings", json=listing_payload(None))
    assert response.status_code == 401


async def test_owner_comes_from_the_token_never_the_body(client, alice: Person, bob: Person):
    place = await place_id(client)
    forged = await client.post(
        "/api/v1/listings",
        headers=alice.headers,
        json=listing_payload(place, owner_id=str(bob.id)),
    )
    assert forged.status_code == 422

    listing = await create(client, alice)
    assert listing["owner_id"] == str(alice.id)
    assert listing["status"] == "draft"
    assert listing["can_manage"] is True


async def test_clients_cannot_set_status_or_ownership_when_editing(client, alice: Person):
    listing = await create(client, alice)
    for field, value in (("status", "active"), ("owner_id", str(uuid.uuid4())), ("org_id", None)):
        response = await client.patch(
            f"/api/v1/listings/{listing['id']}", headers=alice.headers, json={field: value}
        )
        assert response.status_code == 422, field


async def test_drafts_are_private_and_strangers_cannot_edit(client, alice: Person, bob: Person):
    listing = await create(client, alice)
    url = f"/api/v1/listings/{listing['id']}"

    assert (await client.get(url)).status_code == 404
    assert (await client.get(url, headers=bob.headers)).status_code == 404
    assert (await client.get(url, headers=alice.headers)).status_code == 200

    stranger_edit = await client.patch(url, headers=bob.headers, json={"bedrooms": 9})
    assert stranger_edit.status_code == 404
    stranger_delete = await client.delete(url, headers=bob.headers)
    assert stranger_delete.status_code == 404


async def test_owner_can_edit_a_draft_and_price_conversion_is_recorded(client, alice: Person):
    listing = await create(client, alice)
    assert listing["price"]["usd_minor"] == 93_000  # 120,000 KES at the development rate

    changed = await client.patch(
        f"/api/v1/listings/{listing['id']}",
        headers=alice.headers,
        json={
            "title": "Renamed apartment",
            "price": {"amount_minor": 20_000_000, "currency": "KES"},
        },
    )
    assert changed.status_code == 200
    assert changed.json()["title"] == "Renamed apartment"
    assert changed.json()["price"]["usd_minor"] == 155_000


async def test_unknown_currency_and_disallowed_kind_are_rejected(client, alice: Person):
    place = await place_id(client)
    bad_currency = await client.post(
        "/api/v1/listings",
        headers=alice.headers,
        json=listing_payload(place, price={"amount_minor": 100, "currency": "ZZZ"}),
    )
    assert bad_currency.status_code == 422
    assert bad_currency.json()["error"]["code"] == "unknown_currency"

    bad_kind = await client.post(
        "/api/v1/listings",
        headers=alice.headers,
        json=listing_payload(place, listing_kind="short_stay"),
    )
    assert bad_kind.json()["error"]["code"] == "listing_kind_not_allowed"


async def test_incomplete_drafts_cannot_be_submitted(client, alice: Person):
    listing = await create(client, alice, price=None)
    response = await client.post(f"/api/v1/listings/{listing['id']}/submit", headers=alice.headers)
    assert response.status_code == 422
    assert response.json()["error"]["details"] == ["price"]


async def test_new_publishers_wait_for_review_then_go_live(client, alice: Person, staff: Person):
    listing = await create(client, alice)
    url = f"/api/v1/listings/{listing['id']}"

    submitted = await client.post(f"{url}/submit", headers=alice.headers)
    assert submitted.json()["status"] == "in_review"
    assert (await client.get(url)).status_code == 404

    owner_tries = await client.post(
        f"/api/v1/admin/listings/{listing['id']}/decision",
        headers=alice.headers,
        json={"decision": "approve"},
    )
    assert owner_tries.status_code == 403

    approved = await approve(client, staff, listing["id"])
    assert approved.status_code == 200 and approved.json()["status"] == "active"

    public = await client.get(url)
    assert public.status_code == 200
    assert public.json()["owner_id"] is None and public.json()["address"] is None


async def test_trusted_publishers_skip_the_queue(client, alice: Person, staff: Person):
    first = await create(client, alice)
    await client.post(f"/api/v1/listings/{first['id']}/submit", headers=alice.headers)
    await approve(client, staff, first["id"])

    second = await create(client, alice, title="Second listing from a trusted owner")
    submitted = await client.post(f"/api/v1/listings/{second['id']}/submit", headers=alice.headers)
    assert submitted.json()["status"] == "active"


async def test_staff_can_remove_and_the_owner_cannot_resurrect(
    client, alice: Person, staff: Person
):
    listing = await create(client, alice)
    await client.post(f"/api/v1/listings/{listing['id']}/submit", headers=alice.headers)
    await approve(client, staff, listing["id"])

    no_reason = await client.post(
        f"/api/v1/admin/listings/{listing['id']}/decision",
        headers=staff.headers,
        json={"decision": "remove"},
    )
    assert no_reason.status_code == 422

    removed = await client.post(
        f"/api/v1/admin/listings/{listing['id']}/decision",
        headers=staff.headers,
        json={"decision": "remove", "reason": "Misleading photos"},
    )
    assert removed.json()["status"] == "removed"
    assert (await client.get(f"/api/v1/listings/{listing['id']}")).status_code == 404

    revive = await client.post(
        f"/api/v1/listings/{listing['id']}/status", headers=alice.headers, json={"to": "active"}
    )
    assert revive.status_code == 409


async def test_owner_can_mark_under_offer_and_close(client, alice: Person, staff: Person):
    listing = await create(client, alice)
    await client.post(f"/api/v1/listings/{listing['id']}/submit", headers=alice.headers)
    await approve(client, staff, listing["id"])
    url = f"/api/v1/listings/{listing['id']}/status"

    offer = await client.post(url, headers=alice.headers, json={"to": "under_offer"})
    assert offer.json()["status"] == "under_offer"
    closed = await client.post(url, headers=alice.headers, json={"to": "closed"})
    assert closed.json()["status"] == "closed"
    assert (await client.get(f"/api/v1/listings/{listing['id']}")).status_code == 404


async def test_approximate_locations_never_reveal_the_exact_point(
    client, alice: Person, staff: Person
):
    listing = await create(
        client, alice, location={"lat": -1.26712, "lng": 36.81132, "precision": "area"}
    )
    await client.post(f"/api/v1/listings/{listing['id']}/submit", headers=alice.headers)
    await approve(client, staff, listing["id"])
    url = f"/api/v1/listings/{listing['id']}"

    public = (await client.get(url)).json()["location"]
    assert public["precision"] == "area"
    assert (public["lat"], public["lng"]) == (-1.267, 36.811)  # the place centre, not the pin

    owner = (await client.get(url, headers=alice.headers)).json()["location"]
    assert (owner["lat"], owner["lng"]) == (-1.26712, 36.81132)


async def test_street_precision_is_rounded_for_the_public(client, alice: Person, staff: Person):
    listing = await create(
        client, alice, location={"lat": -1.26712, "lng": 36.81132, "precision": "street"}
    )
    await client.post(f"/api/v1/listings/{listing['id']}/submit", headers=alice.headers)
    await approve(client, staff, listing["id"])
    public = (await client.get(f"/api/v1/listings/{listing['id']}")).json()["location"]
    assert (public["lat"], public["lng"]) == (-1.267, 36.811)


async def test_organization_members_can_manage_but_outsiders_cannot_publish_for_it(
    client, alice: Person, bob: Person
):
    org = (
        await client.post(
            "/api/v1/organizations",
            headers=alice.headers,
            json={"kind": "agency", "name": "Acme Realty", "country_code": "KE"},
        )
    ).json()
    place = await place_id(client)

    outsider = await client.post(
        "/api/v1/listings", headers=bob.headers, json=listing_payload(place, org_id=org["id"])
    )
    assert outsider.status_code == 403

    listing = await client.post(
        "/api/v1/listings", headers=alice.headers, json=listing_payload(place, org_id=org["id"])
    )
    assert listing.status_code == 201 and listing.json()["org_id"] == org["id"]


async def test_only_drafts_can_be_deleted(client, alice: Person, staff: Person):
    draft = await create(client, alice)
    assert (
        await client.delete(f"/api/v1/listings/{draft['id']}", headers=alice.headers)
    ).status_code == 204

    live = await create(client, alice)
    await client.post(f"/api/v1/listings/{live['id']}/submit", headers=alice.headers)
    await approve(client, staff, live["id"])
    assert (
        await client.delete(f"/api/v1/listings/{live['id']}", headers=alice.headers)
    ).status_code == 409


async def test_my_listings_only_returns_my_own(client, alice: Person, bob: Person):
    await create(client, alice)
    await create(client, bob, title="Bob's flat")
    mine = (await client.get("/api/v1/listings/mine", headers=alice.headers)).json()
    assert len(mine) == 1 and mine[0]["title"] == "Bright two bedroom apartment"
