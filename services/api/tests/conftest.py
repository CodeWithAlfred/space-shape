import os
import shutil
import subprocess
import sys
import tempfile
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
STORAGE_DIR = Path(tempfile.mkdtemp(prefix="space-storage-"))
os.environ["SPACE_STORAGE_LOCAL_DIR"] = str(STORAGE_DIR)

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
    shutil.rmtree(STORAGE_DIR, ignore_errors=True)
    STORAGE_DIR.mkdir(parents=True, exist_ok=True)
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


# ---------------------------------------------------------------- image helpers


def make_image(
    seed: int = 1, size: tuple[int, int] = (800, 600), fmt: str = "JPEG", **save
) -> bytes:
    """A picture with enough structure that different seeds look different to a perceptual hash."""
    import random
    from io import BytesIO

    from PIL import Image, ImageDraw

    rng = random.Random(seed)
    image = Image.new("RGB", size, (rng.randrange(256), rng.randrange(256), rng.randrange(256)))
    draw = ImageDraw.Draw(image)
    for _ in range(25):
        x0, y0 = rng.randrange(size[0]), rng.randrange(size[1])
        x1, y1 = x0 + rng.randrange(20, size[0] // 2), y0 + rng.randrange(20, size[1] // 2)
        colour = (rng.randrange(256), rng.randrange(256), rng.randrange(256))
        draw.rectangle([x0, y0, x1, y1], fill=colour)
    buffer = BytesIO()
    image.save(buffer, fmt, **save)
    return buffer.getvalue()


async def upload_image(
    client: AsyncClient,
    who: "Person",
    listing_id: str,
    data: bytes,
    *,
    content_type: str = "image/jpeg",
    filename: str = "photo.jpg",
    complete: bool = True,
    kind: str = "photo",
) -> dict:
    """Run the whole client flow: request a link, upload to it, mark the upload complete."""
    requested = await client.post(
        f"/api/v1/listings/{listing_id}/media/uploads",
        headers=who.headers,
        json={
            "files": [
                {
                    "filename": filename,
                    "content_type": content_type,
                    "size_bytes": len(data),
                    "kind": kind,
                }
            ]
        },
    )
    assert requested.status_code == 201, requested.text
    slot = requested.json()["items"][0]
    sent = await client.put(slot["upload"]["url"], content=data, headers=slot["upload"]["headers"])
    assert sent.status_code == 204, sent.text
    if not complete:
        return slot
    done = await client.post(
        f"/api/v1/listings/{listing_id}/media/{slot['media_id']}/complete", headers=who.headers
    )
    assert done.status_code == 200, done.text
    return done.json()


def make_panorama(seed: int = 1, size: tuple[int, int] = (2048, 1024), **save) -> bytes:
    return make_image(seed, size, **save)


def make_video(
    seconds: float = 2,
    size: tuple[int, int] = (640, 360),
    *,
    audio: bool = True,
    metadata: dict[str, str] | None = None,
    suffix: str = "mp4",
    tint: int = 0,
) -> bytes:
    """A real, tiny video made with ffmpeg's test sources."""
    import subprocess
    import tempfile

    width, height = size
    with tempfile.TemporaryDirectory() as scratch:
        out = Path(scratch) / f"clip.{suffix}"
        command = ["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-y"]
        command += [
            "-f",
            "lavfi",
            "-i",
            f"testsrc2=size={width}x{height}:rate=24:duration={seconds}",
        ]
        if audio:
            command += ["-f", "lavfi", "-i", f"sine=frequency=440:duration={seconds}"]
        command += ["-vf", f"hue=h={tint}", "-pix_fmt", "yuv420p"]
        command += ["-c:v", "libvpx" if suffix == "webm" else "libx264"]
        if suffix != "webm":
            command += ["-preset", "ultrafast"]
        if audio:
            command += ["-c:a", "libvorbis" if suffix == "webm" else "aac", "-shortest"]
        for key, value in (metadata or {}).items():
            command += ["-metadata", f"{key}={value}"]
        command.append(str(out))
        subprocess.run(command, check=True, capture_output=True)  # noqa: S603
        return out.read_bytes()


async def publish_listing(
    client: AsyncClient, owner: "Person", staff: "Person", **overrides
) -> str:
    """Create a listing and take it live, whichever route the owner's trust level requires."""
    place = await place_id(client)
    created = await client.post(
        "/api/v1/listings", headers=owner.headers, json=listing_payload(place, **overrides)
    )
    assert created.status_code == 201, created.text
    listing_id = created.json()["id"]
    submitted = await client.post(f"/api/v1/listings/{listing_id}/submit", headers=owner.headers)
    assert submitted.status_code == 200, submitted.text
    if submitted.json()["status"] == "in_review":
        await client.post(
            f"/api/v1/admin/listings/{listing_id}/decision",
            headers=staff.headers,
            json={"decision": "approve"},
        )
    return listing_id
