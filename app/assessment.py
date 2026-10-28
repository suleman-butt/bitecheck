"""Allergen verdict for a product (SPEC-01 §7.2). Pure."""

from app.allergens import in_table_order
from app.models import AllergenResult, AllergenStatus, Assessment, DataQuality, Verdict


def _status(allergen: str, allergens: list[str], traces: list[str]) -> AllergenStatus:
    if allergen in allergens:
        return "contains"
    if allergen in traces:
        return "may_contain"
    return "not_listed"


def assess(
    selected: list[str],
    allergens: list[str],
    traces: list[str],
    data_quality: DataQuality,
) -> Assessment:
    """Results follow §7.1 order; the verdict is the first matching rule of §7.2."""
    results = [
        AllergenResult(allergen=allergen, status=_status(allergen, allergens, traces))
        for allergen in in_table_order(selected)
    ]
    statuses = {result.status for result in results}
    verdict: Verdict
    if "contains" in statuses:
        verdict = "contains"
    elif "may_contain" in statuses:
        verdict = "may_contain"
    elif data_quality == "incomplete":
        verdict = "unknown"
    else:
        verdict = "not_listed"
    return Assessment(selected=selected, verdict=verdict, results=results)
