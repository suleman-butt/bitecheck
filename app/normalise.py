"""Open Food Facts product JSON -> Product (SPEC-01 §8.3). Pure."""

from collections.abc import Mapping
from typing import Any

from app.allergens import map_off_tags
from app.models import Diet, DietStatus, Product

IMAGE_URL_PREFIX = "https://images.openfoodfacts.org/"
NUTRISCORE_GRADES = frozenset("abcde")
UNKNOWN_PRODUCT_NAME = "Unknown product"


def _text(value: object) -> str | None:
    """Trimmed string, or None for missing, non-string or blank values."""
    if not isinstance(value, str):
        return None
    return value.strip() or None


def _tags(value: object) -> list[object]:
    return value if isinstance(value, list) else []


def _brand(value: object) -> str | None:
    text = _text(value)
    return _text(text.split(",", 1)[0]) if text else None


def _image_url(value: object) -> str | None:
    text = _text(value)
    return text if text and text.startswith(IMAGE_URL_PREFIX) else None


def _nutriscore(value: object) -> str | None:
    text = _text(value)
    grade = text.lower() if text else None
    return grade if grade in NUTRISCORE_GRADES else None


def _diet_status(tags: set[str], diet: str) -> DietStatus:
    # A negative tag wins over a doubtful or positive one (DR-067).
    if f"en:non-{diet}" in tags:
        return "no"
    if f"en:maybe-{diet}" in tags:
        return "maybe"
    if f"en:{diet}" in tags:
        return "yes"
    return "unknown"


def _diet(value: object) -> Diet:
    tags = {tag.strip().lower() for tag in _tags(value) if isinstance(tag, str)}
    return Diet(vegan=_diet_status(tags, "vegan"), vegetarian=_diet_status(tags, "vegetarian"))


def normalise_product(product: Mapping[str, Any], requested_barcode: str) -> Product:
    """`product` is the `product` object of an OFF v2 response."""
    ingredients_text = _text(product.get("ingredients_text"))
    allergens_tags = _tags(product.get("allergens_tags"))
    return Product(
        barcode=_text(product.get("code")) or requested_barcode,
        name=_text(product.get("product_name")) or UNKNOWN_PRODUCT_NAME,
        brand=_brand(product.get("brands")),
        quantity=_text(product.get("quantity")),
        image_url=_image_url(product.get("image_front_small_url")),
        nutriscore=_nutriscore(product.get("nutriscore_grade")),
        ingredients_text=ingredients_text,
        allergens=map_off_tags(allergens_tags),
        traces=map_off_tags(_tags(product.get("traces_tags"))),
        diet=_diet(product.get("ingredients_analysis_tags")),
        data_quality="complete" if ingredients_text or allergens_tags else "incomplete",
    )
