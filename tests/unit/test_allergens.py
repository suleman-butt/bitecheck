import pytest

from app.allergens import ALLERGEN_IDS, ALLERGENS, SOURCE, map_off_tags, parse_allergen_ids
from app.errors import ErrorCode, InvalidAllergenError

SPEC_TABLE = [
    ("gluten", "Cereals containing gluten", "en:gluten"),
    ("crustaceans", "Crustaceans", "en:crustaceans"),
    ("eggs", "Eggs", "en:eggs"),
    ("fish", "Fish", "en:fish"),
    ("peanuts", "Peanuts", "en:peanuts"),
    ("soybeans", "Soybeans", "en:soybeans"),
    ("milk", "Milk (incl. lactose)", "en:milk"),
    ("nuts", "Tree nuts", "en:nuts"),
    ("celery", "Celery", "en:celery"),
    ("mustard", "Mustard", "en:mustard"),
    ("sesame", "Sesame seeds", "en:sesame-seeds"),
    ("sulphites", "Sulphur dioxide and sulphites", "en:sulphur-dioxide-and-sulphites"),
    ("lupin", "Lupin", "en:lupin"),
    ("molluscs", "Molluscs", "en:molluscs"),
]


def test_the_14_eu_allergens_match_spec_table_in_order() -> None:
    assert [(a.id, a.label, a.off_tag) for a in ALLERGENS] == SPEC_TABLE
    assert tuple(row[0] for row in SPEC_TABLE) == ALLERGEN_IDS
    assert SOURCE == "Regulation (EU) No 1169/2011, Annex II"


def test_map_off_tags_uses_table_order_and_removes_duplicates() -> None:
    assert map_off_tags(["en:soybeans", "en:milk", "en:nuts", "en:milk"]) == [
        "soybeans",
        "milk",
        "nuts",
    ]


def test_map_off_tags_ignores_unknown_tags_and_non_strings() -> None:
    assert map_off_tags(["en:milk", "en:kiwi", "de:senf", None, 7]) == ["milk"]
    assert map_off_tags([]) == []


def test_map_off_tags_maps_sesame_and_sulphites_tags() -> None:
    assert map_off_tags(["en:sulphur-dioxide-and-sulphites", "en:sesame-seeds"]) == [
        "sesame",
        "sulphites",
    ]


def test_ac_05_3_parse_is_case_insensitive_trimmed_and_deduplicated() -> None:
    assert parse_allergen_ids("MILK, nuts ,milk") == ["milk", "nuts"]


def test_parse_skips_empty_parts() -> None:
    assert parse_allergen_ids(" , milk,,") == ["milk"]
    assert parse_allergen_ids("") == []


def test_ac_05_4_unknown_allergen_ids_are_rejected_with_details() -> None:
    with pytest.raises(InvalidAllergenError) as exc_info:
        parse_allergen_ids("milk,chocolate,Chocolate,kiwi")
    error = exc_info.value
    assert error.code == ErrorCode.INVALID_ALLERGEN
    assert error.status_code == 400
    assert error.details == {"invalid": ["chocolate", "kiwi"]}
