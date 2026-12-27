import uuid

import jwt

from conftest import Person, token_for
from space_shape_api.config import get_settings


async def test_me_requires_a_token(client):
    response = await client.get("/api/v1/me")
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "not_authenticated"


async def test_bad_tokens_are_rejected(client):
    user = uuid.uuid4()
    expired = token_for(user, exp=1)
    wrong_audience = token_for(user, aud="someone-else")
    unsigned = jwt.encode({"sub": str(user)}, "", algorithm="none")
    forged = jwt.encode(
        {"sub": str(user), "aud": "authenticated"}, "wrong-key" * 5, algorithm="HS256"
    )
    for token in (expired, wrong_audience, unsigned, forged, "not-a-token"):
        response = await client.get("/api/v1/me", headers={"Authorization": f"Bearer {token}"})
        assert response.status_code == 401, token
    assert get_settings().jwt_algorithm != "none"


async def test_profile_is_created_on_first_call(client, alice: Person):
    response = await client.get("/api/v1/me", headers=alice.headers)
    assert response.status_code == 200
    assert response.json()["id"] == str(alice.id)
    assert "is_staff" not in response.json()


async def test_profile_update_and_username_rules(client, alice: Person, bob: Person):
    ok = await client.patch(
        "/api/v1/me", headers=alice.headers, json={"username": "Alice_K", "display_name": "Alice"}
    )
    assert ok.status_code == 200 and ok.json()["username"] == "alice_k"

    taken = await client.patch("/api/v1/me", headers=bob.headers, json={"username": "ALICE_K"})
    assert taken.status_code == 409

    bad = await client.patch("/api/v1/me", headers=bob.headers, json={"username": "no spaces!"})
    assert bad.status_code == 422

    staff_attempt = await client.patch("/api/v1/me", headers=bob.headers, json={"is_staff": True})
    assert staff_attempt.status_code == 422


async def test_new_organizations_are_unverified_and_cannot_self_verify(client, alice: Person):
    created = await client.post(
        "/api/v1/organizations",
        headers=alice.headers,
        json={"kind": "agency", "name": "Acme Realty", "country_code": "ke"},
    )
    assert created.status_code == 201
    assert created.json()["verification_status"] == "unverified"

    forged = await client.post(
        "/api/v1/organizations",
        headers=alice.headers,
        json={"kind": "agency", "name": "Fake Realty", "verification_status": "verified"},
    )
    assert forged.status_code == 422

    unknown_market = await client.post(
        "/api/v1/organizations",
        headers=alice.headers,
        json={"kind": "agency", "name": "Nowhere Realty", "country_code": "ZZ"},
    )
    assert unknown_market.status_code == 422
