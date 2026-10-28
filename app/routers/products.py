"""Product lookup and allergen check (FR-05)."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request

from app.allergens import parse_allergen_ids
from app.assessment import assess
from app.barcode import validate_barcode
from app.models import CacheInfo, ErrorResponse, ProductResponse, SourceInfo
from app.off_client import OpenFoodFactsClient

router = APIRouter(prefix="/api/v1", tags=["products"])

PRODUCT_URL = "https://world.openfoodfacts.org/product/{barcode}"


def get_off_client(request: Request) -> OpenFoodFactsClient:
    return request.app.state.off_client


@router.get(
    "/products/{barcode}",
    response_model=ProductResponse,
    responses={
        400: {"model": ErrorResponse, "description": "Invalid barcode or allergen ID"},
        404: {"model": ErrorResponse, "description": "Product not in Open Food Facts"},
        503: {"model": ErrorResponse, "description": "Open Food Facts unavailable"},
    },
)
async def get_product(
    barcode: str,
    client: Annotated[OpenFoodFactsClient, Depends(get_off_client)],
    allergens: Annotated[
        str | None,
        Query(
            description="Comma-separated allergen IDs, e.g. `milk,nuts`. "
            "The verdict is information only, not medical advice.",
        ),
    ] = None,
) -> ProductResponse:
    # Both checks run before any upstream call (AC-05.4, AC-05.5).
    code = validate_barcode(barcode)
    selected = parse_allergen_ids(allergens) if allergens is not None else []

    result = await client.get_product(code)
    product = result.product
    assessment = (
        assess(selected, product.allergens, product.traces, product.data_quality)
        if selected
        else None  # no (or an empty) ?allergens= -> no verdict (DR-015)
    )
    return ProductResponse(
        **product.model_dump(),
        assessment=assessment,
        source=SourceInfo(product_url=PRODUCT_URL.format(barcode=product.barcode)),
        cache=CacheInfo(hit=result.cache_hit, stale=result.stale),
    )
