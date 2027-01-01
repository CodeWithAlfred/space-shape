import re
import uuid

from fastapi import APIRouter, Depends, FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from space_shape_api import __version__
from space_shape_api.config import get_settings
from space_shape_api.db import get_session
from space_shape_api.errors import install_error_handlers
from space_shape_api.logging_config import configure_logging, request_id_var
from space_shape_api.modules.admin.router import router as admin_router
from space_shape_api.modules.identity.router import router as identity_router
from space_shape_api.modules.listings.router import router as listings_router
from space_shape_api.modules.media.dev_router import router as dev_storage_router
from space_shape_api.modules.media.router import router as media_router
from space_shape_api.modules.messaging.router import router as messaging_router
from space_shape_api.modules.notifications.router import router as notifications_router
from space_shape_api.modules.reference.router import router as reference_router
from space_shape_api.modules.saved_searches.router import router as saved_searches_router
from space_shape_api.modules.search.router import router as search_router
from space_shape_api.modules.tours.router import router as tours_router
from space_shape_api.modules.trust.router import admin_router as trust_admin_router
from space_shape_api.modules.trust.router import router as trust_router

_REQUEST_ID = re.compile(r"^[A-Za-z0-9-]{8,64}$")
_SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Cache-Control": "no-store",
}


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging(settings.log_level)
    app = FastAPI(
        title="Space Shape API",
        version=__version__,
        docs_url=None if settings.is_production else "/docs",
        redoc_url=None,
        openapi_url=None if settings.is_production else "/api/v1/openapi.json",
    )
    if settings.cors_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.cors_origins,
            allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
            allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
        )

    @app.middleware("http")
    async def request_context(request: Request, call_next):  # type: ignore[no-untyped-def]
        supplied = request.headers.get("x-request-id", "")
        request_id = supplied if _REQUEST_ID.match(supplied) else uuid.uuid4().hex
        token = request_id_var.set(request_id)
        try:
            response: Response = await call_next(request)
        finally:
            request_id_var.reset(token)
        response.headers["X-Request-ID"] = request_id
        for name, value in _SECURITY_HEADERS.items():
            response.headers.setdefault(name, value)
        return response

    install_error_handlers(app)

    health = APIRouter(tags=["health"])

    @health.get("/health")
    async def liveness() -> dict[str, str]:
        return {"status": "ok", "version": __version__}

    @health.get("/health/ready")
    async def readiness(session: AsyncSession = Depends(get_session)) -> dict[str, str]:
        await session.execute(text("SELECT 1"))
        return {"status": "ready"}

    api = APIRouter(prefix="/api/v1")
    for router in (
        reference_router,
        identity_router,
        listings_router,
        media_router,
        tours_router,
        messaging_router,
        notifications_router,
        saved_searches_router,
        trust_router,
        trust_admin_router,
        search_router,
        admin_router,
    ):
        api.include_router(router)
    app.include_router(health)
    if settings.storage_backend == "local" and not settings.is_production:
        app.include_router(dev_storage_router)
    app.include_router(api)
    return app


app = create_app()
