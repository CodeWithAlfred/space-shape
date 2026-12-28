"""Object storage behind one interface: S3-compatible in production, a folder in development."""

import asyncio
import hashlib
import hmac
import shutil
import time
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from functools import lru_cache
from pathlib import Path
from typing import Any, Protocol
from urllib.parse import quote

import boto3
from botocore.config import Config
from botocore.exceptions import ClientError

from space_shape_api.config import Settings, get_settings


@dataclass(frozen=True, slots=True)
class ObjectInfo:
    size: int
    content_type: str | None


@dataclass(frozen=True, slots=True)
class PresignedUpload:
    url: str
    method: str
    headers: dict[str, str]
    expires_at: datetime


class ObjectStorage(Protocol):
    async def presign_put(
        self, key: str, content_type: str, size_bytes: int, ttl_seconds: int
    ) -> PresignedUpload: ...

    async def head(self, key: str) -> ObjectInfo | None: ...

    async def get(self, key: str) -> bytes: ...

    async def put(self, key: str, data: bytes, content_type: str) -> None: ...

    async def delete(self, key: str) -> None: ...

    async def download_to(self, key: str, path: Path) -> None: ...

    async def put_file(self, key: str, path: Path, content_type: str) -> None: ...

    def public_url(self, key: str) -> str: ...


# ------------------------------------------------------------------ signed local uploads


def upload_signature(secret: str, key: str, content_type: str, size: int, expires: int) -> str:
    message = f"PUT\n{key}\n{content_type}\n{size}\n{expires}".encode()
    return hmac.new(secret.encode(), message, hashlib.sha256).hexdigest()


def verify_upload_signature(
    secret: str, key: str, content_type: str, size: int, expires: int, signature: str
) -> bool:
    if expires < int(time.time()):
        return False
    expected = upload_signature(secret, key, content_type, size, expires)
    return hmac.compare_digest(expected, signature)


class LocalStorage:
    """Files on disk. Development and tests only; uploads go to the API's own dev endpoint."""

    def __init__(self, settings: Settings) -> None:
        self._root = Path(settings.storage_local_dir).resolve()
        self._secret = settings.signing_secret
        self._public_base = settings.public_base_url.rstrip("/")
        self._media_base = settings.media_base_url

    def path_for(self, key: str) -> Path:
        path = (self._root / key).resolve()
        if self._root not in path.parents:
            raise ValueError("storage key escapes the storage folder")
        return path

    async def presign_put(
        self, key: str, content_type: str, size_bytes: int, ttl_seconds: int
    ) -> PresignedUpload:
        expires = int(time.time()) + ttl_seconds
        signature = upload_signature(self._secret, key, content_type, size_bytes, expires)
        url = (
            f"{self._public_base}/_dev/storage/{quote(key)}"
            f"?exp={expires}&size={size_bytes}&ct={quote(content_type, safe='')}&sig={signature}"
        )
        return PresignedUpload(
            url=url,
            method="PUT",
            headers={"Content-Type": content_type},
            expires_at=datetime.fromtimestamp(expires, UTC),
        )

    async def head(self, key: str) -> ObjectInfo | None:
        path = self.path_for(key)
        if not await asyncio.to_thread(path.is_file):
            return None
        content_type = None
        sidecar = path.with_name(path.name + ".ct")
        if await asyncio.to_thread(sidecar.is_file):
            content_type = await asyncio.to_thread(sidecar.read_text)
        return ObjectInfo(
            size=(await asyncio.to_thread(path.stat)).st_size, content_type=content_type
        )

    async def get(self, key: str) -> bytes:
        return await asyncio.to_thread(self.path_for(key).read_bytes)

    async def put(self, key: str, data: bytes, content_type: str) -> None:
        path = self.path_for(key)

        def _write() -> None:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
            path.with_name(path.name + ".ct").write_text(content_type)

        await asyncio.to_thread(_write)

    async def delete(self, key: str) -> None:
        path = self.path_for(key)

        def _remove() -> None:
            path.unlink(missing_ok=True)
            path.with_name(path.name + ".ct").unlink(missing_ok=True)

        await asyncio.to_thread(_remove)

    async def download_to(self, key: str, path: Path) -> None:
        await asyncio.to_thread(shutil.copyfile, self.path_for(key), path)

    async def put_file(self, key: str, path: Path, content_type: str) -> None:
        target = self.path_for(key)

        def _copy() -> None:
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, target)
            target.with_name(target.name + ".ct").write_text(content_type)

        await asyncio.to_thread(_copy)

    def public_url(self, key: str) -> str:
        return f"{self._media_base}/{quote(key)}"


# ------------------------------------------------------------------ S3 and S3-compatible


class S3Storage:
    """Works with AWS S3 and S3-compatible stores (R2, MinIO). Credentials come from the
    standard AWS environment variables or the host's role."""

    def __init__(self, settings: Settings) -> None:
        if not settings.s3_bucket:
            raise ValueError("SPACE_S3_BUCKET is required for the s3 storage backend")
        self._bucket = settings.s3_bucket
        self._media_base = settings.media_base_url
        self._client: Any = boto3.client(
            "s3",
            region_name=settings.s3_region,
            endpoint_url=settings.s3_endpoint_url,
            config=Config(signature_version="s3v4"),
        )

    async def presign_put(
        self, key: str, content_type: str, size_bytes: int, ttl_seconds: int
    ) -> PresignedUpload:
        url = await asyncio.to_thread(
            self._client.generate_presigned_url,
            "put_object",
            Params={"Bucket": self._bucket, "Key": key, "ContentType": content_type},
            ExpiresIn=ttl_seconds,
        )
        return PresignedUpload(
            url=url,
            method="PUT",
            headers={"Content-Type": content_type},
            expires_at=datetime.now(UTC) + timedelta(seconds=ttl_seconds),
        )

    async def head(self, key: str) -> ObjectInfo | None:
        try:
            result = await asyncio.to_thread(self._client.head_object, Bucket=self._bucket, Key=key)
        except ClientError as error:
            if error.response.get("Error", {}).get("Code") in ("404", "NoSuchKey", "NotFound"):
                return None
            raise
        return ObjectInfo(size=result["ContentLength"], content_type=result.get("ContentType"))

    async def get(self, key: str) -> bytes:
        result = await asyncio.to_thread(self._client.get_object, Bucket=self._bucket, Key=key)
        return await asyncio.to_thread(result["Body"].read)

    async def put(self, key: str, data: bytes, content_type: str) -> None:
        extra: dict[str, str] = {}
        if key.startswith("public/"):
            extra["CacheControl"] = "public, max-age=31536000, immutable"
        await asyncio.to_thread(
            self._client.put_object,
            Bucket=self._bucket,
            Key=key,
            Body=data,
            ContentType=content_type,
            **extra,
        )

    async def delete(self, key: str) -> None:
        await asyncio.to_thread(self._client.delete_object, Bucket=self._bucket, Key=key)

    async def download_to(self, key: str, path: Path) -> None:
        await asyncio.to_thread(self._client.download_file, self._bucket, key, str(path))

    async def put_file(self, key: str, path: Path, content_type: str) -> None:
        extra = {"ContentType": content_type}
        if key.startswith("public/"):
            extra["CacheControl"] = "public, max-age=31536000, immutable"
        await asyncio.to_thread(
            self._client.upload_file, str(path), self._bucket, key, ExtraArgs=extra
        )

    def public_url(self, key: str) -> str:
        return f"{self._media_base}/{quote(key)}"


@lru_cache
def get_storage() -> ObjectStorage:
    settings = get_settings()
    if settings.storage_backend == "s3":
        return S3Storage(settings)
    return LocalStorage(settings)
