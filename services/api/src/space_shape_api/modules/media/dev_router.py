"""Development-only endpoints that stand in for S3 and the CDN. Never mounted in production."""

import mimetypes

from fastapi import APIRouter, Request
from fastapi.responses import FileResponse, Response

from space_shape_api.config import get_settings
from space_shape_api.errors import AppError
from space_shape_api.modules.media.storage import LocalStorage, get_storage, verify_upload_signature

router = APIRouter(prefix="/_dev", include_in_schema=False)


@router.put("/storage/{key:path}", status_code=204)
async def dev_upload(
    key: str, request: Request, exp: int, size: int, ct: str, sig: str
) -> Response:
    settings = get_settings()
    if not verify_upload_signature(settings.signing_secret, key, ct, size, exp, sig):
        raise AppError(403, "invalid_signature", "This upload link is not valid or has expired.")
    declared = request.headers.get("content-length")
    if declared is None or int(declared) != size or size > settings.largest_upload_bytes:
        raise AppError(422, "size_mismatch", "The file size does not match the upload link.")
    if request.headers.get("content-type") != ct:
        raise AppError(422, "content_type_mismatch", "The content type does not match the link.")
    body = await request.body()
    if len(body) != size:
        raise AppError(422, "size_mismatch", "The file size does not match the upload link.")
    await get_storage().put(key, body, ct)
    return Response(status_code=204)


@router.get("/media/{key:path}")
async def dev_media(key: str) -> FileResponse:
    storage = get_storage()
    if not key.startswith("public/") or not isinstance(storage, LocalStorage):
        raise AppError(404, "not_found", "Not found.")
    try:
        path = storage.path_for(key)
    except ValueError:
        raise AppError(404, "not_found", "Not found.") from None
    if not path.is_file():
        raise AppError(404, "not_found", "Not found.")
    content_type = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    return FileResponse(
        path, media_type=content_type, headers={"Cache-Control": "public, max-age=3600"}
    )
