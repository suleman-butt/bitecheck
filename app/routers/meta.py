"""Build and deployment metadata (FR-03)."""

from fastapi import APIRouter, Request

from app.config import Settings
from app.models import VersionResponse

router = APIRouter(tags=["meta"])


@router.get("/version", response_model=VersionResponse)
async def version(request: Request) -> VersionResponse:
    settings: Settings = request.app.state.settings
    return VersionResponse(
        service="bitecheck",
        version=settings.app_version,
        commit_sha=settings.git_commit_sha,
        build_time=settings.build_time,
        environment=settings.app_env,
    )
