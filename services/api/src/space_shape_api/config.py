from functools import lru_cache
from typing import Literal

from pydantic import SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="SPACE_", env_file=".env", extra="ignore")

    environment: Literal["local", "test", "staging", "production"] = "local"
    database_url: str = "postgresql+asyncpg://space:space@localhost:5432/space_shape"
    jwt_secret: SecretStr
    jwt_algorithm: str = "HS256"
    jwt_audience: str | None = "authenticated"
    jwt_issuer: str | None = None
    cors_origins: list[str] = []
    log_level: str = "INFO"
    listing_ttl_days: int = 90
    seed_dir: str = "seeds/dev"

    # Media storage. "local" is for development and tests only; staging and production use S3.
    storage_backend: Literal["local", "s3"] = "local"
    storage_local_dir: str = "var/storage"
    storage_signing_secret: SecretStr | None = None
    public_base_url: str = "http://localhost:8000"
    media_public_base_url: str | None = None  # CDN or bucket address for public image variants
    s3_bucket: str | None = None
    s3_region: str | None = None
    s3_endpoint_url: str | None = None  # set for S3-compatible stores such as R2 or MinIO
    # Limits per media kind. Photos, floor plans and panoramas are images; videos are short clips.
    media_max_bytes: dict[str, int] = {
        "photo": 10 * 1024 * 1024,
        "floorplan": 10 * 1024 * 1024,
        "panorama": 40 * 1024 * 1024,
        "video": 200 * 1024 * 1024,
    }
    media_max_per_kind: dict[str, int] = {"photo": 30, "floorplan": 5, "panorama": 20, "video": 3}
    media_allowed_types: dict[str, list[str]] = {
        "photo": ["image/jpeg", "image/png", "image/webp"],
        "floorplan": ["image/jpeg", "image/png", "image/webp"],
        "panorama": ["image/jpeg", "image/png", "image/webp"],
        "video": ["video/mp4", "video/quicktime", "video/webm"],
    }
    media_max_pixels: int = 50_000_000
    media_variants: dict[str, int] = {"thumb": 320, "medium": 960, "large": 1920}
    panorama_max_pixels: int = 100_000_000
    panorama_variants: dict[str, int] = {"preview": 1024, "standard": 4096, "high": 8192}
    panorama_aspect_tolerance: float = 0.1  # equirectangular images are 2:1, give or take
    panorama_max_hotspots: int = 20
    video_max_seconds: int = 90
    video_max_dimension: int = 4096
    video_renditions: list[int] = [720, 1080]  # output heights; never enlarged
    video_timeout_seconds: int = 300
    tour_max_per_listing: int = 5
    message_max_length: int = 4000
    messaging_messages_per_minute: int = 20
    messaging_new_conversations_per_day: int = 20
    saved_searches_per_user: int = 20
    alert_digest_max_listings: int = 50
    upload_url_ttl_seconds: int = 900
    phash_max_distance: int = 4
    outbox_max_attempts: int = 5

    @field_validator("jwt_algorithm")
    @classmethod
    def _no_unsigned_tokens(cls, value: str) -> str:
        if value.lower() == "none":
            raise ValueError("unsigned tokens are not allowed")
        return value

    @model_validator(mode="after")
    def _production_guards(self) -> "Settings":
        if self.environment in ("staging", "production"):
            secret = self.jwt_secret.get_secret_value()
            if len(secret) < 32 or secret.startswith("change-me"):
                raise ValueError(
                    "SPACE_JWT_SECRET must be a strong, unique value in this environment"
                )
            if self.storage_backend != "s3" or not self.s3_bucket or not self.media_public_base_url:
                raise ValueError("staging and production need S3 storage and a media base URL")
        return self

    @property
    def is_production(self) -> bool:
        return self.environment == "production"

    @property
    def largest_upload_bytes(self) -> int:
        return max(self.media_max_bytes.values())

    @property
    def signing_secret(self) -> str:
        return (self.storage_signing_secret or self.jwt_secret).get_secret_value()

    @property
    def media_base_url(self) -> str:
        return (self.media_public_base_url or f"{self.public_base_url}/_dev/media").rstrip("/")


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]
