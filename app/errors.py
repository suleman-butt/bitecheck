"""Domain exceptions, error codes and the uniform error format (SPEC-01 FR-06)."""

import logging
from enum import StrEnum
from typing import Any

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.logging_config import request_id_ctx

logger = logging.getLogger("bitecheck.errors")


class ErrorCode(StrEnum):
    VALIDATION_ERROR = "VALIDATION_ERROR"
    INVALID_BARCODE = "INVALID_BARCODE"
    INVALID_ALLERGEN = "INVALID_ALLERGEN"
    PRODUCT_NOT_FOUND = "PRODUCT_NOT_FOUND"
    UPSTREAM_UNAVAILABLE = "UPSTREAM_UNAVAILABLE"
    INTERNAL_ERROR = "INTERNAL_ERROR"
    # Framework-level errors (unknown route, wrong method); see DECISIONS.md DR-006.
    NOT_FOUND = "NOT_FOUND"
    METHOD_NOT_ALLOWED = "METHOD_NOT_ALLOWED"
    HTTP_ERROR = "HTTP_ERROR"


class AppError(Exception):
    """Base for domain errors. Subclasses set `status_code` and `code`."""

    status_code: int = 500
    code: ErrorCode = ErrorCode.INTERNAL_ERROR

    def __init__(
        self,
        message: str,
        details: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.details = details or {}
        self.headers = headers


class InvalidBarcodeError(AppError):
    status_code = 400
    code = ErrorCode.INVALID_BARCODE


class InvalidAllergenError(AppError):
    status_code = 400
    code = ErrorCode.INVALID_ALLERGEN


class ProductNotFoundError(AppError):
    status_code = 404
    code = ErrorCode.PRODUCT_NOT_FOUND

    def __init__(self, barcode: str) -> None:
        super().__init__(
            f"Product '{barcode}' was not found in Open Food Facts.",
            details={
                "add_product_url": (
                    f"https://world.openfoodfacts.org/cgi/product.pl?type=add&code={barcode}"
                )
            },
        )


class UpstreamUnavailableError(AppError):
    status_code = 503
    code = ErrorCode.UPSTREAM_UNAVAILABLE
    RETRY_AFTER_SECONDS = 30

    def __init__(self) -> None:
        super().__init__(
            "The product database is busy or unavailable. Please try again in a moment.",
            headers={"Retry-After": str(self.RETRY_AFTER_SECONDS)},
        )


def error_response(
    status_code: int,
    code: ErrorCode,
    message: str,
    details: dict[str, Any] | None = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    body = {
        "error": {
            "code": code.value,
            "message": message,
            "details": details or {},
            "request_id": request_id_ctx.get(),
        }
    }
    return JSONResponse(body, status_code=status_code, headers=headers)


def internal_error_response() -> JSONResponse:
    return error_response(500, ErrorCode.INTERNAL_ERROR, "An unexpected error occurred.")


async def _handle_app_error(_request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, AppError)
    return error_response(exc.status_code, exc.code, exc.message, exc.details, exc.headers)


async def _handle_validation_error(_request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, RequestValidationError)
    return error_response(
        422,
        ErrorCode.VALIDATION_ERROR,
        "The request is invalid.",
        {"errors": jsonable_encoder(exc.errors())},
    )


async def _handle_http_error(_request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, StarletteHTTPException)
    code = {404: ErrorCode.NOT_FOUND, 405: ErrorCode.METHOD_NOT_ALLOWED}.get(
        exc.status_code, ErrorCode.HTTP_ERROR
    )
    return error_response(exc.status_code, code, str(exc.detail), headers=exc.headers)


def register_exception_handlers(app: FastAPI) -> None:
    """Unhandled exceptions are turned into 500s by the request middleware (DR-007)."""
    app.add_exception_handler(AppError, _handle_app_error)
    app.add_exception_handler(RequestValidationError, _handle_validation_error)
    app.add_exception_handler(StarletteHTTPException, _handle_http_error)
