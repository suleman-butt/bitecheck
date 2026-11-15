"""Request ID, access log, security headers and last-resort error handling (FR-07, FR-08)."""

import logging
import re
import time
import uuid

from starlette.datastructures import Headers, MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.errors import internal_error_response
from app.logging_config import request_id_ctx

access_logger = logging.getLogger("bitecheck.access")
error_logger = logging.getLogger("bitecheck.errors")

REQUEST_ID_HEADER = "X-Request-ID"
# Incoming IDs are echoed and logged, so only accept a safe charset (DR-005).
_VALID_REQUEST_ID = re.compile(r"^[A-Za-z0-9._-]{1,128}$")

STRICT_CSP = (
    "default-src 'self'; "
    "img-src 'self' https://images.openfoodfacts.org data: blob:; "
    "media-src 'self' blob:; "
    "connect-src 'self'; "
    "style-src 'self'; "
    "script-src 'self'; "
    "frame-ancestors 'none'"
)
# Swagger UI loads its assets from a CDN and uses an inline script (DR-003).
DOCS_CSP = (
    "default-src 'self'; "
    "img-src 'self' data: https://fastapi.tiangolo.com; "
    "connect-src 'self'; "
    "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
    "script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
    "frame-ancestors 'none'"
)
DOCS_PATHS = frozenset({"/docs", "/docs/oauth2-redirect"})

COMMON_SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "Permissions-Policy": "camera=(self), geolocation=(), microphone=()",
}


# The page and its files must be revalidated (ETag / Last-Modified) on every load, so a
# browser never keeps running an old app.js or styles.css after a deployment.
PAGE_CACHE_CONTROL = "no-cache"


def security_headers(path: str) -> dict[str, str]:
    csp = DOCS_CSP if path in DOCS_PATHS else STRICT_CSP
    headers = {"Content-Security-Policy": csp, **COMMON_SECURITY_HEADERS}
    if path == "/" or path.startswith("/static/"):
        headers["Cache-Control"] = PAGE_CACHE_CONTROL
    return headers


def _incoming_request_id(scope: Scope) -> str | None:
    value = Headers(scope=scope).get(REQUEST_ID_HEADER)
    if value and _VALID_REQUEST_ID.match(value):
        return value
    return None


def _route_template(scope: Scope) -> str:
    """The matched route template (e.g. /api/v1/products/{barcode}), never the query string."""
    route = scope.get("route")
    template = getattr(route, "path_format", None) or getattr(route, "path", None)
    return template or scope["path"]


class RequestContextMiddleware:
    """Pure ASGI middleware, so it also wraps responses for unhandled exceptions."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        request_id = _incoming_request_id(scope) or str(uuid.uuid4())
        token = request_id_ctx.set(request_id)
        start = time.perf_counter()
        status_code = 500
        response_started = False
        headers_to_add = {REQUEST_ID_HEADER: request_id, **security_headers(scope["path"])}

        async def send_wrapper(message: Message) -> None:
            nonlocal status_code, response_started
            if message["type"] == "http.response.start":
                response_started = True
                status_code = message["status"]
                headers = MutableHeaders(scope=message)
                for name, value in headers_to_add.items():
                    headers[name] = value
            await send(message)

        try:
            await self.app(scope, receive, send_wrapper)
        except Exception:
            error_logger.exception("unhandled exception")
            if response_started:
                raise
            await internal_error_response()(scope, receive, send_wrapper)
        finally:
            route = _route_template(scope)
            level = logging.DEBUG if route.startswith("/health/") else logging.INFO
            access_logger.log(
                level,
                "request completed",
                extra={
                    "request_id": request_id,
                    "method": scope["method"],
                    "route": route,
                    "status_code": status_code,
                    "duration_ms": round((time.perf_counter() - start) * 1000, 2),
                },
            )
            request_id_ctx.reset(token)
