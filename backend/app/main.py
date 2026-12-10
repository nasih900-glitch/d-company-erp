"""FastAPI application entrypoint.

This module exposes the ASGI app. It must not import anything that
performs I/O at import time. All wiring happens inside `create_app`.
"""

from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager, suppress
from typing import TYPE_CHECKING

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from redis.asyncio import Redis
from sqlalchemy import text

from app import __version__
from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.db import async_engine
from app.core.errors import register_exception_handlers
from app.core.logging import configure_logging, get_logger
from app.core.middleware import (
    ClientCompatibilityMiddleware,
    IdempotencyMiddleware,
    RealtimeBroadcastMiddleware,
    RequestBodyLimitMiddleware,
    RequestContextMiddleware,
    TimingMiddleware,
)
from app.core.redis_clients import close_request_path_redis_client
from app.services.audit.recorder import install_audit_listeners
from app.services.client_updates.runtime_parity_supervisor import (
    maintain_public_runtime_parity,
    refresh_active_public_runtime_parity,
)
from app.services.integrations.google_sheets_runtime import maintain_google_sheets_mirror

if TYPE_CHECKING:
    from collections.abc import AsyncIterator

settings = get_settings()
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Application lifespan — startup and shutdown hooks."""
    configure_logging(settings)
    install_audit_listeners()
    logger.info("erp.startup", env=settings.env, version=app.version)
    parity_task: asyncio.Task[None] | None = None
    sheets_task: asyncio.Task[None] | None = None
    if settings.env == "prod":
        try:
            # If an update was already active before a process restart, warm
            # its attestation before accepting the first legacy-client poll.
            await refresh_active_public_runtime_parity(settings)
        except Exception as exc:  # noqa: BLE001 - startup remains fail-closed, not unavailable
            logger.warning(
                "android_update.runtime_attestation_startup_failed",
                error_type=type(exc).__name__,
            )
        parity_task = asyncio.create_task(
            maintain_public_runtime_parity(settings),
            name="android-update-runtime-parity",
        )
    if settings.env != "test":
        sheets_task = asyncio.create_task(
            maintain_google_sheets_mirror(),
            name="google-sheets-mirror-dispatcher",
        )
    try:
        yield
    finally:
        if parity_task is not None:
            parity_task.cancel()
            with suppress(asyncio.CancelledError):
                await parity_task
        if sheets_task is not None:
            sheets_task.cancel()
            with suppress(asyncio.CancelledError):
                await sheets_task
        logger.info("erp.shutdown")


def create_app() -> FastAPI:
    """Application factory.

    Kept as a function so tests can build a fresh app with overridden
    settings or dependencies.
    """
    app = FastAPI(
        title="D Company ERP",
        version=__version__,
        description="Production-grade café + gaming lounge ERP.",
        docs_url="/docs" if settings.expose_docs else None,
        redoc_url="/redoc" if settings.expose_docs else None,
        openapi_url="/openapi.json" if settings.expose_docs else None,
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=[
            "X-Held-Orders-Page",
            "X-Next-Held-Order-Cursor",
            "X-Customer-Directory-Revision",
            "X-Customer-Directory-Company-Id",
        ],
    )
    app.add_middleware(
        ClientCompatibilityMiddleware,
        resolve_android_policy=True,
        android_minimum=settings.android_min_supported_version_code,
        android_latest=settings.android_latest_version_code,
        policy_revision=settings.client_compatibility_policy_revision,
        android_update_url=(
            str(settings.android_update_url) if settings.android_update_url else None
        ),
        android_latest_version_name=settings.android_latest_version_name,
        android_release_notes=settings.android_update_release_notes,
        android_apk_sha256=settings.android_update_apk_sha256,
        android_apk_size_bytes=settings.android_update_apk_size_bytes,
        android_apk_signing_cert_sha256=settings.android_update_signing_cert_sha256,
        ios_minimum=settings.ios_min_supported_version_code,
        ios_latest=settings.ios_latest_version_code,
        ios_update_url=str(settings.ios_update_url) if settings.ios_update_url else None,
        require_native_headers=settings.require_native_version_headers,
        message=settings.client_update_message,
    )
    app.add_middleware(RequestContextMiddleware)
    app.add_middleware(TimingMiddleware)
    app.add_middleware(RealtimeBroadcastMiddleware)
    app.add_middleware(IdempotencyMiddleware)
    app.add_middleware(
        RequestBodyLimitMiddleware,
        max_bytes=settings.max_request_body_bytes,
    )

    register_exception_handlers(app)

    app.include_router(api_router, prefix=settings.api_prefix)

    @app.get("/healthz", tags=["meta"])
    async def healthz() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/readyz", tags=["meta"])
    async def readyz() -> dict[str, object]:
        checks: dict[str, str] = {}
        try:
            async with async_engine.connect() as conn:
                await conn.execute(text("select 1"))
        except Exception as exc:
            logger.warning("erp.readyz_failed", dependency="database", error=str(exc))
            checks["database"] = "down"
        else:
            checks["database"] = "ok"

        redis = Redis.from_url(
            str(settings.redis_url),
            decode_responses=True,
            socket_connect_timeout=2,
            socket_timeout=2,
        )
        try:
            await redis.ping()
        except Exception as exc:
            logger.warning("erp.readyz_failed", dependency="redis", error=str(exc))
            checks["redis"] = "down"
        else:
            checks["redis"] = "ok"
        finally:
            await close_request_path_redis_client(redis)

        if "down" in checks.values():
            raise HTTPException(
                status_code=503,
                detail={
                    "status": "not_ready",
                    "checks": checks,
                },
            )
        return {"status": "ready", "checks": checks}

    return app


app = create_app()
