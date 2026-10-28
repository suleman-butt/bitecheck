"""Pydantic response models."""

from typing import Any, Literal

from pydantic import BaseModel


class LiveResponse(BaseModel):
    status: Literal["ok"]


class ReadyResponse(BaseModel):
    status: Literal["ready", "starting", "shutting_down"]


class VersionResponse(BaseModel):
    service: Literal["bitecheck"]
    version: str
    commit_sha: str
    build_time: str
    environment: str


class ErrorDetail(BaseModel):
    code: str
    message: str
    details: dict[str, Any]
    request_id: str | None


class ErrorResponse(BaseModel):
    error: ErrorDetail
