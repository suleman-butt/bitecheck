"""The 14 allergens of Regulation (EU) No 1169/2011, Annex II (SPEC-01 §7.1). Pure."""

from collections.abc import Iterable
from dataclasses import dataclass

from app.errors import InvalidAllergenError

SOURCE = "Regulation (EU) No 1169/2011, Annex II"


@dataclass(frozen=True)
class Allergen:
    id: str
    label: str
    off_tag: str


# Order matters: API lists and assessment results follow this table.
ALLERGENS: tuple[Allergen, ...] = (
    Allergen("gluten", "Cereals containing gluten", "en:gluten"),
    Allergen("crustaceans", "Crustaceans", "en:crustaceans"),
    Allergen("eggs", "Eggs", "en:eggs"),
    Allergen("fish", "Fish", "en:fish"),
    Allergen("peanuts", "Peanuts", "en:peanuts"),
    Allergen("soybeans", "Soybeans", "en:soybeans"),
    Allergen("milk", "Milk (incl. lactose)", "en:milk"),
    Allergen("nuts", "Tree nuts", "en:nuts"),
    Allergen("celery", "Celery", "en:celery"),
    Allergen("mustard", "Mustard", "en:mustard"),
    Allergen("sesame", "Sesame seeds", "en:sesame-seeds"),
    Allergen("sulphites", "Sulphur dioxide and sulphites", "en:sulphur-dioxide-and-sulphites"),
    Allergen("lupin", "Lupin", "en:lupin"),
    Allergen("molluscs", "Molluscs", "en:molluscs"),
)

ALLERGEN_IDS: tuple[str, ...] = tuple(a.id for a in ALLERGENS)
_ID_BY_TAG = {a.off_tag: a.id for a in ALLERGENS}


def in_table_order(ids: Iterable[str]) -> list[str]:
    """Known IDs from `ids`, in §7.1 order, without duplicates."""
    wanted = set(ids)
    return [allergen_id for allergen_id in ALLERGEN_IDS if allergen_id in wanted]


def map_off_tags(tags: Iterable[object]) -> list[str]:
    """Map Open Food Facts taxonomy tags to our IDs; unknown tags are ignored."""
    return in_table_order(
        _ID_BY_TAG[tag] for tag in tags if isinstance(tag, str) and tag in _ID_BY_TAG
    )


def parse_allergen_ids(raw: str) -> list[str]:
    """Parse `?allergens=MILK, nuts ,milk` into ["milk", "nuts"] (first-seen order).

    Raises InvalidAllergenError listing every unknown ID.
    """
    selected: list[str] = []
    invalid: list[str] = []
    for part in raw.split(","):
        allergen_id = part.strip().lower()
        if not allergen_id:
            continue
        target = selected if allergen_id in ALLERGEN_IDS else invalid
        if allergen_id not in target:
            target.append(allergen_id)
    if invalid:
        raise InvalidAllergenError(
            f"Unknown allergen ID(s): {', '.join(invalid)}.", details={"invalid": invalid}
        )
    return selected
