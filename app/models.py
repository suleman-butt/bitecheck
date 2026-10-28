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


DataQuality = Literal["complete", "incomplete"]
AllergenStatus = Literal["contains", "may_contain", "not_listed"]
Verdict = Literal["contains", "may_contain", "not_listed", "unknown"]


class Product(BaseModel):
    """A product normalised from Open Food Facts (SPEC-01 §8.3)."""

    barcode: str
    name: str
    brand: str | None
    quantity: str | None
    image_url: str | None
    nutriscore: Literal["a", "b", "c", "d", "e"] | None
    ingredients_text: str | None
    allergens: list[str]
    traces: list[str]
    data_quality: DataQuality


class AllergenResult(BaseModel):
    allergen: str
    status: AllergenStatus


class Assessment(BaseModel):
    selected: list[str]
    verdict: Verdict
    results: list[AllergenResult]


class ErrorDetail(BaseModel):
    code: str
    message: str
    details: dict[str, Any]
    request_id: str | None


class ErrorResponse(BaseModel):
    error: ErrorDetail
