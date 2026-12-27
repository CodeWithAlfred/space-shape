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
        return self

    @property
    def is_production(self) -> bool:
        return self.environment == "production"


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]
