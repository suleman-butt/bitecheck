import json
from pathlib import Path

import pytest

from app.normalise import normalise_product

FIXTURES = Path(__file__).parent.parent / "fixtures" / "off"


def _fixture_product(name: str) -> dict:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))["product"]


# --- whole fixtures -------------------------------------------------------------


def test_ac_12_1_found_contains_fixture() -> None:
    product = normalise_product(_fixture_product("found_contains.json"), "3017624010701")
    assert product.model_dump() == {
        "barcode": "3017624010701",
        "name": "Nutella",
        "brand": "Ferrero",
        "quantity": "400.0 g",
        "image_url": "https://images.openfoodfacts.org/images/products/301/762/401/0701/front_en.54.200.jpg",
        "nutriscore": "e",
        "ingredients_text": (
            "sugar, palm oil, hazelnuts, skimmed milk powder, fat reduced cocoa, "
            "emulsifier, vanillin."
        ),
        "allergens": ["soybeans", "milk", "nuts"],
        "traces": [],
        "diet": {"vegan": "unknown", "vegetarian": "unknown"},
        "data_quality": "complete",
    }


def test_ac_12_1_found_traces_fixture() -> None:
    product = normalise_product(_fixture_product("found_traces.json"), "96385074")
    assert product.allergens == []
    assert product.traces == ["peanuts", "nuts"]
    assert product.diet.vegan == "yes"
    assert product.diet.vegetarian == "yes"
    assert product.brand == "Example Bakery"
    assert product.data_quality == "complete"


def test_ac_12_1_found_incomplete_fixture() -> None:
    product = normalise_product(_fixture_product("found_incomplete.json"), "4006381333931")
    assert product.name == "Test Shopidoo"
    assert product.brand is None
    assert product.quantity is None
    assert product.ingredients_text is None
    assert product.nutriscore is None
    assert product.data_quality == "incomplete"


def test_ac_12_1_found_unknown_tags_fixture_maps_only_milk() -> None:
    product = normalise_product(_fixture_product("found_unknown_tags.json"), "036000291452")
    assert product.allergens == ["milk"]
    assert product.image_url is None  # field missing in fixture


# --- one rule per row of §8.3 ----------------------------------------------------


def test_ac_12_1_empty_product_uses_all_fallbacks() -> None:
    product = normalise_product({}, "96385074")
    assert product.model_dump() == {
        "barcode": "96385074",
        "name": "Unknown product",
        "brand": None,
        "quantity": None,
        "image_url": None,
        "nutriscore": None,
        "ingredients_text": None,
        "allergens": [],
        "traces": [],
        "diet": {"vegan": "unknown", "vegetarian": "unknown"},
        "data_quality": "incomplete",
    }


@pytest.mark.parametrize(("code", "expected"), [("0012345600012", "0012345600012"), ("  ", "x")])
def test_ac_12_1_barcode_from_code_with_fallback(code: str, expected: str) -> None:
    assert normalise_product({"code": code}, "x").barcode == expected


@pytest.mark.parametrize(
    ("value", "expected"),
    [("  Nutella  ", "Nutella"), ("", "Unknown product"), (None, "Unknown product")],
)
def test_ac_12_1_name(value: object, expected: str) -> None:
    assert normalise_product({"product_name": value}, "x").name == expected


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("Ferrero, test", "Ferrero"),
        ("  Ferrero  ", "Ferrero"),
        (" , Other", None),
        ("", None),
        (None, None),
        (["Ferrero"], None),
    ],
)
def test_ac_12_1_brand_is_first_value(value: object, expected: str | None) -> None:
    assert normalise_product({"brands": value}, "x").brand == expected


@pytest.mark.parametrize(("value", "expected"), [(" 400 g ", "400 g"), ("", None), (None, None)])
def test_ac_12_1_quantity(value: object, expected: str | None) -> None:
    assert normalise_product({"quantity": value}, "x").quantity == expected


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (
            "https://images.openfoodfacts.org/images/a.jpg",
            "https://images.openfoodfacts.org/images/a.jpg",
        ),
        ("https://images.openfoodfacts.net/images/a.jpg", None),  # staging host
        ("http://images.openfoodfacts.org/images/a.jpg", None),
        ("https://evil.example/https://images.openfoodfacts.org/", None),
        ("", None),
        (None, None),
    ],
)
def test_ac_12_1_image_url_must_be_on_off_image_host(value: object, expected: str | None) -> None:
    assert normalise_product({"image_front_small_url": value}, "x").image_url == expected


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("a", "a"),
        ("E", "e"),
        (" c ", "c"),
        ("unknown", None),
        ("not-applicable", None),
        ("f", None),
        ("", None),
        (None, None),
    ],
)
def test_ac_12_1_nutriscore(value: object, expected: str | None) -> None:
    assert normalise_product({"nutriscore_grade": value}, "x").nutriscore == expected


@pytest.mark.parametrize(
    ("value", "expected"), [(" Sugar. ", "Sugar."), ("  ", None), (None, None)]
)
def test_ac_12_1_ingredients_text(value: object, expected: str | None) -> None:
    assert normalise_product({"ingredients_text": value}, "x").ingredients_text == expected


def test_ac_12_1_allergens_and_traces_are_mapped_in_table_order() -> None:
    product = normalise_product(
        {
            "allergens_tags": ["en:nuts", "en:gluten", "en:nuts", "en:kiwi"],
            "traces_tags": ["en:sesame-seeds", "en:celery"],
        },
        "x",
    )
    assert product.allergens == ["gluten", "nuts"]
    assert product.traces == ["celery", "sesame"]


def test_ac_12_1_tags_that_are_not_lists_are_ignored() -> None:
    product = normalise_product({"allergens_tags": "en:milk", "traces_tags": None}, "x")
    assert product.allergens == []
    assert product.traces == []
    assert product.data_quality == "incomplete"


@pytest.mark.parametrize(
    ("product", "expected"),
    [
        ({"ingredients_text": "Water."}, "complete"),
        ({"allergens_tags": ["en:milk"]}, "complete"),
        # Spec: any non-empty allergens_tags counts, even tags we do not map.
        ({"allergens_tags": ["en:kiwi"]}, "complete"),
        ({"ingredients_text": "   ", "allergens_tags": []}, "incomplete"),
        ({"traces_tags": ["en:nuts"]}, "incomplete"),
    ],
)
def test_ac_12_1_data_quality(product: dict, expected: str) -> None:
    assert normalise_product(product, "x").data_quality == expected


# --- vegan / vegetarian from ingredients_analysis_tags (DR-067) ---------------------


@pytest.mark.parametrize(
    ("tags", "vegan", "vegetarian"),
    [
        (["en:vegan", "en:vegetarian"], "yes", "yes"),
        (["en:palm-oil", "en:non-vegan", "en:vegetarian"], "no", "yes"),
        (["en:non-vegan", "en:non-vegetarian"], "no", "no"),
        (["en:maybe-vegan", "en:maybe-vegetarian"], "maybe", "maybe"),
        (["en:vegan-status-unknown", "en:vegetarian-status-unknown"], "unknown", "unknown"),
        ([" EN:Vegan "], "yes", "unknown"),
        (["en:vegan", "en:non-vegan"], "no", "unknown"),
        (["en:vegan", "en:maybe-vegan"], "maybe", "unknown"),
        ([], "unknown", "unknown"),
        ("en:vegan", "unknown", "unknown"),
        ([None, 3, "en:vegetarian"], "unknown", "yes"),
    ],
)
def test_diet_from_ingredients_analysis_tags(tags: object, vegan: str, vegetarian: str) -> None:
    diet = normalise_product({"ingredients_analysis_tags": tags}, "x").diet
    assert (diet.vegan, diet.vegetarian) == (vegan, vegetarian)


def test_diet_missing_field_is_unknown() -> None:
    diet = normalise_product({}, "x").diet
    assert (diet.vegan, diet.vegetarian) == ("unknown", "unknown")
