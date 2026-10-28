"""Liveness and readiness probes (FR-01, FR-02)."""

from dataclasses import dataclass

from fastapi import APIRouter, Request, Response

from app.models import LiveResponse, ReadyResponse

router = APIRouter(tags=["health"])


@dataclass
class Lifecycle:
    """Per-process readiness state. Never depends on Open Food Facts (AC-02.2)."""

    ready: bool = False
    shutting_down: bool = False


@router.get("/health/live", response_model=LiveResponse)
async def live() -> LiveResponse:
    return LiveResponse(status="ok")


@router.get(
    "/health/ready",
    response_model=ReadyResponse,
    responses={503: {"model": ReadyResponse, "description": "Starting or shutting down"}},
)
async def ready(request: Request, response: Response) -> ReadyResponse:
    lifecycle: Lifecycle = request.app.state.lifecycle
    if lifecycle.shutting_down:
        response.status_code = 503
        return ReadyResponse(status="shutting_down")
    if not lifecycle.ready:
        response.status_code = 503
        return ReadyResponse(status="starting")
    return ReadyResponse(status="ready")
