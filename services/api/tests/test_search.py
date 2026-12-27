from conftest import Person, listing_payload, place_id


async def publish(client, owner: Person, staff: Person, *, place: str | None = None, **overrides):
    place = place or await place_id(client)
    created = await client.post(
        "/api/v1/listings", headers=owner.headers, json=listing_payload(place, **overrides)
    )
    assert created.status_code == 201, created.text
    listing = created.json()
    submitted = await client.post(f"/api/v1/listings/{listing['id']}/submit", headers=owner.headers)
    if submitted.json()["status"] == "in_review":  # trusted owners go live without a reviewer
        await client.post(
            f"/api/v1/admin/listings/{listing['id']}/decision",
            headers=staff.headers,
            json={"decision": "approve"},
        )
    return listing


async def search(client, **params):
    response = await client.get("/api/v1/search/listings", params={"country": "KE", **params})
    assert response.status_code == 200, response.text
    return response.json()


async def test_only_active_listings_are_searchable(
    client, alice: Person, bob: Person, staff: Person
):
    await publish(client, alice, staff)
    draft = await client.post(
        "/api/v1/listings", headers=bob.headers, json=listing_payload(await place_id(client))
    )
    assert draft.status_code == 201
    results = await search(client)
    assert len(results["items"]) == 1


async def test_country_is_a_hard_filter_and_unknown_parameters_are_rejected(
    client, alice: Person, staff: Person
):
    await publish(client, alice, staff)
    assert (await search(client, country="US"))["items"] == []
    unknown = await client.get("/api/v1/search/listings", params={"country": "KE", "owner_id": "x"})
    assert unknown.status_code == 422
    missing = await client.get("/api/v1/search/listings")
    assert missing.status_code == 422


async def test_price_filters(client, alice: Person, staff: Person):
    await publish(
        client,
        alice,
        staff,
        title="Cheap flat",
        price={"amount_minor": 5_000_000, "currency": "KES", "period": "month"},
    )
    await publish(
        client,
        alice,
        staff,
        title="Pricey flat",
        price={"amount_minor": 50_000_000, "currency": "KES", "period": "month"},
    )

    native = await search(client, currency="KES", max_price=10_000_000)
    assert [i["title"] for i in native["items"]] == ["Cheap flat"]
    usd = await search(client, min_usd=100_000)
    assert [i["title"] for i in usd["items"]] == ["Pricey flat"]
    no_currency = await client.get(
        "/api/v1/search/listings", params={"country": "KE", "max_price": 1}
    )
    assert no_currency.status_code == 422


async def test_text_kind_and_bedroom_filters(client, alice: Person, staff: Person):
    await publish(client, alice, staff, title="Garden maisonette", bedrooms=4)
    await publish(client, alice, staff, title="Studio near the market", bedrooms=0)
    assert len((await search(client, q="maisonette"))["items"]) == 1
    assert len((await search(client, bedrooms_min=3))["items"]) == 1
    assert len((await search(client, listing_kind="sale"))["items"]) == 0


async def test_place_filter_includes_child_places(client, alice: Person, staff: Person):
    await publish(client, alice, staff, place=await place_id(client, "westlands"))
    nairobi = await place_id(client, "nairobi")
    kilimani = await place_id(client, "kilimani")
    assert len((await search(client, place_id=nairobi))["items"]) == 1
    assert len((await search(client, place_id=kilimani))["items"]) == 0


async def test_map_and_radius_search_use_the_public_point(client, alice: Person, staff: Person):
    exact = await publish(client, alice, staff, title="Exact pin")
    hidden = await publish(
        client,
        alice,
        staff,
        title="Hidden pin",
        location={"lat": -1.26712, "lng": 36.81132, "precision": "area"},
    )
    around_pin = dict(min_lng=36.8112, min_lat=-1.2672, max_lng=36.8114, max_lat=-1.2670)
    found = [i["id"] for i in (await search(client, **around_pin))["items"]]
    assert exact["id"] in found
    # The hidden pin sits at the same spot, but search only knows the area centre.
    assert hidden["id"] not in found
    far = await search(client, min_lng=36.70, min_lat=-1.40, max_lng=36.75, max_lat=-1.35)
    assert far["items"] == []

    near = await search(client, near_lat=-1.2671, near_lng=36.8111, radius_m=500)
    assert len(near["items"]) == 2
    nowhere = await search(client, near_lat=-1.30, near_lng=36.70, radius_m=500)
    assert nowhere["items"] == []

    crossing = await client.get(
        "/api/v1/search/listings",
        params={"country": "KE", "min_lng": 10, "max_lng": -10, "min_lat": 0, "max_lat": 1},
    )
    assert crossing.status_code == 422
    partial = await client.get(
        "/api/v1/search/listings", params={"country": "KE", "min_lng": 1, "min_lat": 1}
    )
    assert partial.status_code == 422


async def test_hidden_pin_is_not_discoverable_by_a_tiny_box_when_it_differs_from_the_centre(
    client, alice: Person, staff: Person
):
    place = await place_id(client, "kilimani")  # centre: -1.2900, 36.7850
    hidden = await publish(
        client,
        alice,
        staff,
        place=place,
        title="Hidden in Kilimani",
        location={"lat": -1.2951, "lng": 36.7799, "precision": "area"},
    )
    around_secret = dict(min_lng=36.7798, min_lat=-1.2952, max_lng=36.7800, max_lat=-1.2950)
    assert (await search(client, **around_secret))["items"] == []
    around_centre = dict(min_lng=36.7849, min_lat=-1.2901, max_lng=36.7851, max_lat=-1.2899)
    assert [i["id"] for i in (await search(client, **around_centre))["items"]] == [hidden["id"]]


async def test_keyset_pagination_walks_every_result_once(client, alice: Person, staff: Person):
    for n in range(5):
        await publish(
            client,
            alice,
            staff,
            title=f"Apartment number {n}",
            price={"amount_minor": (n + 1) * 1_000_000, "currency": "KES", "period": "month"},
        )

    for sort in ("newest", "price_usd_asc", "price_usd_desc"):
        seen, cursor = [], None
        for _ in range(10):
            params = {"limit": 2, "sort": sort} | ({"cursor": cursor} if cursor else {})
            page = await search(client, **params)
            seen += [i["id"] for i in page["items"]]
            cursor = page["next_cursor"]
            if not cursor:
                break
        assert len(seen) == 5 and len(set(seen)) == 5, sort

    asc = [
        i["price"]["amount_minor"] for i in (await search(client, sort="price_usd_asc"))["items"]
    ]
    assert asc == sorted(asc)

    bad = await client.get("/api/v1/search/listings", params={"country": "KE", "cursor": "garbage"})
    assert bad.status_code == 400
