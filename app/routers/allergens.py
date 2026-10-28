"""The list of the 14 EU allergens (FR-04)."""

from fastapi import APIRouter

from app.allergens import ALLERGENS, SOURCE
from app.models import AllergenItem, AllergenListResponse

router = APIRouter(prefix="/api/v1", tags=["allergens"])


@router.get("/allergens", response_model=AllergenListResponse)
async def list_allergens() -> AllergenListResponse:
    return AllergenListResponse(
        items=[AllergenItem(id=a.id, label=a.label) for a in ALLERGENS], source=SOURCE
    )
