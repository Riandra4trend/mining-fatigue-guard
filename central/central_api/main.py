"""Application factory. ``uvicorn central_api.main:create_app --factory`` or ``python -m central_api serve``."""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from datetime import UTC, datetime

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from guard_contracts.demo_site import DEMO_SITE
from guard_contracts.site import SiteLayout
from guard_contracts.version import app_version

from .api import alerts, edge, fleet, health, reports, shelving, ws
from .background import background
from .db import Base, make_engine, make_sessions, transaction
from .errors import install_error_handlers
from .hub import Hub
from .request_context import RequestContextMiddleware
from .services import config as config_service
from .settings import CentralSettings

log = logging.getLogger(__name__)

ROUTERS = (health.router, edge.router, alerts.router, shelving.router, fleet.router, reports.router, ws.router)


def utc_now() -> datetime:
    return datetime.now(UTC)


def create_app(
    settings: CentralSettings | None = None,
    clock: Callable[[], datetime] = utc_now,
    site: SiteLayout = DEMO_SITE,
    run_background: bool = True,
) -> FastAPI:
    """``run_background`` starts the retention and shelf-expiry loops; tests switch it off and call them directly."""
    config = settings or CentralSettings()
    engine = make_engine(config.database_url)
    Base.metadata.create_all(engine)
    sessions = make_sessions(engine)
    with transaction(sessions) as session:
        config_service.current(session, clock())

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        async with background(app, run_background):
            log.info("central started", extra={"version": app_version()})
            yield
        engine.dispose()

    app = FastAPI(title="Mining Fatigue Guard central API", version=app_version(), lifespan=lifespan)
    app.state.settings, app.state.sessions, app.state.clock = config, sessions, clock
    app.state.site, app.state.hub = site, Hub()
    app.add_middleware(
        CORSMiddleware,
        allow_origins=config.cors_list(),
        allow_methods=["GET", "POST", "PUT"],
        allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
    )
    app.add_middleware(RequestContextMiddleware)
    install_error_handlers(app)
    for router in ROUTERS:
        app.include_router(router)
    return app
