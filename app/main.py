"""App factory: routers, middleware, exception handlers, static files."""

import logging
import signal
import time
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from pathlib import Path
from types import FrameType
from typing import Any

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import Settings
from app.errors import register_exception_handlers
from app.logging_config import configure_logging
from app.middleware import RequestContextMiddleware
from app.off_client import Clock, OpenFoodFactsClient, build_http_client
from app.routers import allergens, health, meta, products
from app.routers.health import Lifecycle

logger = logging.getLogger("bitecheck")

STATIC_DIR = Path(__file__).parent / "static"

DESCRIPTION = (
    "Check food products against the 14 EU allergens (Regulation (EU) No 1169/2011, "
    "Annex II) using Open Food Facts data. Information only, not medical advice."
)

SignalHandler = Callable[[int, FrameType | None], Any]


def make_sigterm_handler(lifecycle: Lifecycle, previous: SignalHandler) -> SignalHandler:
    """Flip readiness to 503 first, then let uvicorn start its graceful shutdown."""

    def handler(signum: int, frame: FrameType | None) -> None:
        lifecycle.shutting_down = True
        logger.info("SIGTERM received, readiness now reports shutting_down")
        previous(signum, frame)

    return handler


def install_sigterm_hook(lifecycle: Lifecycle) -> Callable[[], None]:
    """Chain onto an existing Python SIGTERM handler (uvicorn's). Returns an undo function."""
    previous = signal.getsignal(signal.SIGTERM)
    if not callable(previous):
        return lambda: None
    handler = make_sigterm_handler(lifecycle, previous)
    try:
        signal.signal(signal.SIGTERM, handler)
    except ValueError:  # not in the main thread (e.g. the test client)
        return lambda: None

    def restore() -> None:
        if signal.getsignal(signal.SIGTERM) is handler:
            signal.signal(signal.SIGTERM, previous)

    return restore


def create_app(settings: Settings | None = None, clock: Clock = time.monotonic) -> FastAPI:
    """`clock` drives cache TTLs and the rate limiter; tests inject a fake one."""
    settings = settings or Settings()
    configure_logging(settings.log_level)
    lifecycle = Lifecycle()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        restore_signal = install_sigterm_hook(lifecycle)
        http_client = build_http_client(settings)
        app.state.off_client = OpenFoodFactsClient(http_client, settings, clock)
        lifecycle.ready = True
        logger.info(
            "BiteCheck started",
            extra={"version": settings.app_version, "environment": settings.app_env},
        )
        try:
            yield
        finally:
            lifecycle.shutting_down = True
            await http_client.aclose()
            restore_signal()
            logger.info("BiteCheck stopped")

    app = FastAPI(
        title="BiteCheck API",
        version=settings.app_version,
        description=DESCRIPTION,
        docs_url="/docs",
        redoc_url=None,
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )
    app.state.settings = settings
    app.state.lifecycle = lifecycle

    register_exception_handlers(app)
    app.add_middleware(RequestContextMiddleware)

    app.include_router(health.router)
    app.include_router(meta.router)
    app.include_router(allergens.router)
    app.include_router(products.router)

    @app.get("/", include_in_schema=False)
    async def index() -> FileResponse:
        return FileResponse(STATIC_DIR / "index.html", media_type="text/html")

    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
    return app


app = create_app()
