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
DietStatus = Literal["yes", "no", "maybe", "unknown"]


class Diet(BaseModel):
    """Vegan / vegetarian status from Open Food Facts' ingredient analysis (DR-067)."""

    vegan: DietStatus
    vegetarian: DietStatus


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
    diet: Diet
    data_quality: DataQuality


class AllergenResult(BaseModel):
    allergen: str
    status: AllergenStatus


class Assessment(BaseModel):
    selected: list[str]
    verdict: Verdict
    results: list[AllergenResult]


class AllergenItem(BaseModel):
    id: str
    label: str


class AllergenListResponse(BaseModel):
    items: list[AllergenItem]
    source: str


class SourceInfo(BaseModel):
    name: Literal["Open Food Facts"] = "Open Food Facts"
    product_url: str
    licence: Literal["ODbL 1.0"] = "ODbL 1.0"


class CacheInfo(BaseModel):
    hit: bool
    stale: bool


class ProductResponse(Product):
    assessment: Assessment | None
    source: SourceInfo
    cache: CacheInfo


class ErrorDetail(BaseModel):
    code: str
    message: str
    details: dict[str, Any]
    request_id: str | None


class ErrorResponse(BaseModel):
    error: ErrorDetail
