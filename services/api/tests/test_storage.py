import time

import pytest
from moto import mock_aws

from space_shape_api.config import Settings
from space_shape_api.modules.media.storage import (
    LocalStorage,
    S3Storage,
    upload_signature,
    verify_upload_signature,
)

SECRET = "unit-test-signing-secret"


def test_signature_accepts_the_exact_request_only():
    expires = int(time.time()) + 60
    sig = upload_signature(SECRET, "private/a", "image/jpeg", 100, expires)
    assert verify_upload_signature(SECRET, "private/a", "image/jpeg", 100, expires, sig)
    assert not verify_upload_signature(SECRET, "private/b", "image/jpeg", 100, expires, sig)
    assert not verify_upload_signature(SECRET, "private/a", "image/png", 100, expires, sig)
    assert not verify_upload_signature(SECRET, "private/a", "image/jpeg", 101, expires, sig)
    assert not verify_upload_signature("other-secret", "private/a", "image/jpeg", 100, expires, sig)


def test_signature_expires():
    past = int(time.time()) - 1
    sig = upload_signature(SECRET, "private/a", "image/jpeg", 100, past)
    assert not verify_upload_signature(SECRET, "private/a", "image/jpeg", 100, past, sig)


def test_local_storage_cannot_escape_its_folder(tmp_path):
    storage = LocalStorage(Settings(jwt_secret="x", storage_local_dir=str(tmp_path)))
    for key in ("../outside", "private/../../outside", "/etc/passwd"):
        with pytest.raises(ValueError):
            storage.path_for(key)


async def test_local_storage_roundtrip(tmp_path):
    storage = LocalStorage(Settings(jwt_secret="x", storage_local_dir=str(tmp_path)))
    assert await storage.head("public/a.webp") is None
    await storage.put("public/a.webp", b"hello", "image/webp")
    info = await storage.head("public/a.webp")
    assert (info.size, info.content_type) == (5, "image/webp")
    assert await storage.get("public/a.webp") == b"hello"
    await storage.delete("public/a.webp")
    assert await storage.head("public/a.webp") is None


async def test_s3_storage_roundtrip_and_presigned_url(monkeypatch):
    import boto3

    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "test")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "test")
    with mock_aws():
        boto3.client("s3", region_name="us-east-1").create_bucket(Bucket="space-test")
        settings = Settings(
            jwt_secret="x",
            storage_backend="s3",
            s3_bucket="space-test",
            s3_region="us-east-1",
            media_public_base_url="https://cdn.example.com",
        )
        storage = S3Storage(settings)

        presigned = await storage.presign_put("private/originals/x/y", "image/jpeg", 123, 600)
        assert presigned.method == "PUT"
        assert "X-Amz-Signature" in presigned.url and "space-test" in presigned.url
        assert presigned.headers == {"Content-Type": "image/jpeg"}

        assert await storage.head("public/a.webp") is None
        await storage.put("public/a.webp", b"pixels", "image/webp")
        info = await storage.head("public/a.webp")
        assert (info.size, info.content_type) == (6, "image/webp")
        assert await storage.get("public/a.webp") == b"pixels"
        assert storage.public_url("public/a.webp") == "https://cdn.example.com/public/a.webp"
        await storage.delete("public/a.webp")
        assert await storage.head("public/a.webp") is None


def test_production_refuses_local_storage_and_weak_settings():
    base = {"jwt_secret": "s" * 40, "environment": "production"}
    with pytest.raises(ValueError):
        Settings(**base)  # local storage is not allowed
    with pytest.raises(ValueError):
        Settings(**base, storage_backend="s3", s3_bucket="b")  # needs a public media URL
    ok = Settings(
        **base, storage_backend="s3", s3_bucket="b", media_public_base_url="https://cdn.example.com"
    )
    assert ok.is_production
