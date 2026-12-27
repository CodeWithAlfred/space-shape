from dataclasses import dataclass
from uuid import UUID

import jwt
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from space_shape_api.config import Settings, get_settings
from space_shape_api.errors import AppError

_bearer = HTTPBearer(auto_error=False)


@dataclass(frozen=True, slots=True)
class Principal:
    """Who is calling. Always derived from the verified token, never from the request body."""

    user_id: UUID


def decode_token(token: str, settings: Settings) -> Principal:
    try:
        claims = jwt.decode(
            token,
            settings.jwt_secret.get_secret_value(),
            algorithms=[settings.jwt_algorithm],
            audience=settings.jwt_audience,
            issuer=settings.jwt_issuer,
            options={"require": ["sub", "exp"], "verify_aud": settings.jwt_audience is not None},
        )
        return Principal(user_id=UUID(str(claims["sub"])))
    except (jwt.PyJWTError, ValueError):
        raise AppError(401, "invalid_token", "The access token is missing or not valid.") from None


async def get_principal(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
    settings: Settings = Depends(get_settings),
) -> Principal:
    if credentials is None:
        raise AppError(401, "not_authenticated", "Sign in to continue.")
    return decode_token(credentials.credentials, settings)


async def get_optional_principal(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
    settings: Settings = Depends(get_settings),
) -> Principal | None:
    if credentials is None:
        return None
    return decode_token(credentials.credentials, settings)
