import os
import subprocess
import sys
import uuid
from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta
from pathlib import Path

import jwt
import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text

os.environ["SPACE_ENVIRONMENT"] = "test"
os.environ["SPACE_DATABASE_URL"] = os.environ.get(
    "SPACE_TEST_DATABASE_URL", "postgresql+asyncpg://space:space@localhost:5432/space_shape_test"
)
os.environ["SPACE_JWT_SECRET"] = "test-secret-not-for-production-use-0123456789"
os.environ["SPACE_SEED_DIR"] = str(Path(__file__).parent.parent / "seeds" / "dev")

from space_shape_api.cli import seed_dev  # noqa: E402
from space_shape_api.config import get_settings  # noqa: E402
from space_shape_api.db import Base, get_sessionmaker  # noqa: E402
from space_shape_api.main import app  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def migrated_database() -> None:
    """Build the schema with the real migrations, so tests exercise what production runs."""
    root = Path(__file__).parent.parent
    subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"], cwd=root, check=True)


@pytest_asyncio.fixture(autouse=True)
async def fresh_data(migrated_database: None) -> AsyncIterator[None]:
    tables = ", ".join(f'"{name}"' for name in Base.metadata.tables)
    async with get_sessionmaker()() as session:
        await session.execute(text(f"TRUNCATE {tables} RESTART IDENTITY CASCADE"))
        await session.commit()
    await seed_dev(Path(os.environ["SPACE_SEED_DIR"]))
    yield


@pytest_asyncio.fixture
async def client() -> AsyncIterator[AsyncClient]:
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c


def token_for(user_id: uuid.UUID, **overrides: object) -> str:
    settings = get_settings()
    claims = {
        "sub": str(user_id),
        "aud": settings.jwt_audience,
        "exp": datetime.now(UTC) + timedelta(hours=1),
    } | overrides
    return jwt.encode(claims, settings.jwt_secret.get_secret_value(), algorithm="HS256")


class Person:
    def __init__(self) -> None:
        self.id = uuid.uuid4()
        self.headers = {"Authorization": f"Bearer {token_for(self.id)}"}


@pytest.fixture
def alice() -> Person:
    return Person()


@pytest.fixture
def bob() -> Person:
    return Person()


@pytest_asyncio.fixture
async def staff(client: AsyncClient) -> Person:
    from space_shape_api.cli import grant_staff

    person = Person()
    await grant_staff(person.id)
    return person


async def place_id(client: AsyncClient, slug: str = "westlands") -> str:
    response = await client.get("/api/v1/places", params={"country": "KE", "q": slug})
    return response.json()[0]["id"]


def listing_payload(place: str | None, **overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "country_code": "KE",
        "listing_kind": "rent",
        "category": "residential",
        "property_type": "apartment",
        "title": "Bright two bedroom apartment",
        "description": "Close to shops and transport.",
        "locale": "en",
        "place_id": place,
        "price": {"amount_minor": 12_000_000, "currency": "KES", "period": "month"},
        "bedrooms": 2,
        "location": {"lat": -1.26712, "lng": 36.81132, "precision": "exact"},
    }
    return payload | overrides
