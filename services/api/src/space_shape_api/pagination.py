import base64
import json
from typing import Any

from space_shape_api.errors import AppError


def encode_cursor(values: list[Any]) -> str:
    raw = json.dumps(values, separators=(",", ":"), default=str).encode()
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def decode_cursor(cursor: str, size: int) -> list[Any]:
    try:
        padded = cursor + "=" * (-len(cursor) % 4)
        values = json.loads(base64.urlsafe_b64decode(padded))
    except (ValueError, json.JSONDecodeError):
        raise AppError(400, "invalid_cursor", "The pagination cursor is not valid.") from None
    if not isinstance(values, list) or len(values) != size:
        raise AppError(400, "invalid_cursor", "The pagination cursor is not valid.")
    return values
