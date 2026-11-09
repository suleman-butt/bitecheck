from collections.abc import Callable

import httpx
import pytest
import respx
from fastapi.testclient import TestClient

from tests.conftest import OFF_HOST, FakeClock

NUTELLA = "3017624010701"
URL = f"/api/v1/products/{NUTELLA}"


def test_ac_05_1_found_product_returns_normalised_fields(client: TestClient, off_api) -> None:
    off_api(NUTELLA, "found_contains.json")
    response = client.get(URL)
    assert response.status_code == 200
    assert response.json() == {
        "barcode": NUTELLA,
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
        "assessment": None,
        "source": {
            "name": "Open Food Facts",
            "product_url": f"https://world.openfoodfacts.org/product/{NUTELLA}",
            "licence": "ODbL 1.0",
        },
        "cache": {"hit": False, "stale": False},
    }


def test_ac_05_2_verdict_and_results_in_table_order(client: TestClient, off_api) -> None:
    off_api(NUTELLA, "found_contains.json")
    response = client.get(URL, params={"allergens": "milk,nuts,gluten"})
    assert response.json()["assessment"] == {
        "selected": ["milk", "nuts", "gluten"],
        "verdict": "contains",
        "results": [
            {"allergen": "gluten", "status": "not_listed"},
            {"allergen": "milk", "status": "contains"},
            {"allergen": "nuts", "status": "contains"},
        ],
    }


def test_ac_05_3_allergen_query_is_normalised(client: TestClient, off_api) -> None:
    off_api(NUTELLA, "found_contains.json")
    response = client.get(f"{URL}?allergens=MILK,%20nuts%20,milk")
    assert response.json()["assessment"]["selected"] == ["milk", "nuts"]


@pytest.mark.parametrize("query", ["?allergens=", "?allergens=%20,%20"])
def test_empty_allergen_query_gives_no_assessment(client: TestClient, off_api, query) -> None:
    off_api(NUTELLA, "found_contains.json")
    assert client.get(URL + query).json()["assessment"] is None


def test_may_contain_and_unknown_verdicts(client: TestClient, off_api) -> None:
    off_api("96385074", "found_traces.json")
    off_api("4006381333931", "found_incomplete.json")
    traces = client.get("/api/v1/products/96385074?allergens=nuts").json()
    incomplete = client.get("/api/v1/products/4006381333931?allergens=gluten").json()
    assert traces["assessment"]["verdict"] == "may_contain"
    assert incomplete["assessment"]["verdict"] == "unknown"


def test_ac_05_4_unknown_allergen_returns_400_without_upstream_call(
    client: TestClient, off_api
) -> None:
    route = off_api(NUTELLA, "found_contains.json")
    response = client.get(URL, params={"allergens": "milk,chocolate"})
    assert response.status_code == 400
    error = response.json()["error"]
    assert error["code"] == "INVALID_ALLERGEN"
    assert error["details"] == {"invalid": ["chocolate"]}
    assert not route.called


@pytest.mark.parametrize("barcode", ["4006381333932", "12345", "40063813339AB"])
def test_ac_05_5_invalid_barcode_returns_400_without_upstream_call(
    client: TestClient, network_guard: respx.MockRouter, barcode: str
) -> None:
    off_route = network_guard.route(host=OFF_HOST)
    response = client.get(f"/api/v1/products/{barcode}")
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "INVALID_BARCODE"
    assert not off_route.called


def test_ac_05_5_error_message_matches_spec(client: TestClient) -> None:
    error = client.get("/api/v1/products/4006381333932").json()["error"]
    assert error["message"] == "Barcode '4006381333932' has an invalid check digit."


def test_ac_05_6_unknown_product_returns_404_with_add_link(client: TestClient, off_api) -> None:
    off_api(NUTELLA, "not_found.json", status=404)
    response = client.get(URL)
    assert response.status_code == 404
    error = response.json()["error"]
    assert error["code"] == "PRODUCT_NOT_FOUND"
    assert error["details"] == {
        "add_product_url": (
            f"https://world.openfoodfacts.org/cgi/product.pl?type=add&code={NUTELLA}"
        )
    }


@pytest.mark.parametrize(
    "side_effect",
    [httpx.ReadTimeout("slow"), httpx.Response(500), httpx.Response(429)],
)
def test_ac_05_7_upstream_failure_returns_503_with_retry_after(
    client: TestClient, off_api, side_effect
) -> None:
    off_api(NUTELLA, side_effect=side_effect)
    response = client.get(URL)
    assert response.status_code == 503
    assert response.headers["Retry-After"] == "30"
    error = response.json()["error"]
    assert error["code"] == "UPSTREAM_UNAVAILABLE"
    assert error["request_id"] == response.headers["X-Request-ID"]


def test_ac_05_8_stale_entry_served_when_upstream_fails(
    client: TestClient, off_api, network_guard: respx.MockRouter, clock: FakeClock
) -> None:
    off_api(NUTELLA, "found_contains.json")
    assert client.get(URL).status_code == 200
    clock.advance(86401)
    network_guard.routes.clear()
    off_api(NUTELLA, side_effect=httpx.Response(502))
    response = client.get(URL)
    assert response.status_code == 200
    assert response.json()["cache"] == {"hit": True, "stale": True}
    assert response.json()["name"] == "Nutella"


def test_ac_05_9_second_request_is_served_from_cache(client: TestClient, off_api) -> None:
    route = off_api(NUTELLA, "found_contains.json")
    client.get(URL)
    response = client.get(URL, params={"allergens": "milk"})
    assert response.json()["cache"] == {"hit": True, "stale": False}
    assert response.json()["assessment"]["verdict"] == "contains"
    assert route.call_count == 1


def test_ac_05_10_rate_limit_without_cache_returns_503_without_call(
    make_client: Callable[..., TestClient], off_api, clock: FakeClock
) -> None:
    client = make_client(
        clock=clock, off_base_url=f"https://{OFF_HOST}", off_max_requests_per_minute=1
    )
    first = off_api(NUTELLA, "found_contains.json")
    second = off_api("96385074", "found_traces.json")
    assert client.get(URL).status_code == 200
    response = client.get("/api/v1/products/96385074")
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "UPSTREAM_UNAVAILABLE"
    assert response.headers["Retry-After"] == "30"
    assert (first.call_count, second.call_count) == (1, 0)


def test_unknown_tags_are_ignored(client: TestClient, off_api) -> None:
    off_api("036000291452", "found_unknown_tags.json")
    body = client.get("/api/v1/products/036000291452?allergens=mustard").json()
    assert body["allergens"] == ["milk"]
    assert body["assessment"]["verdict"] == "not_listed"


def test_barcode_with_surrounding_whitespace_is_accepted(client: TestClient, off_api) -> None:
    off_api(NUTELLA, "found_contains.json")
    assert client.get(f"/api/v1/products/%20{NUTELLA}%20").status_code == 200


def test_openapi_documents_product_endpoint(client: TestClient) -> None:
    paths = client.get("/openapi.json").json()["paths"]
    operation = paths["/api/v1/products/{barcode}"]["get"]
    assert {"200", "400", "404", "503"} <= set(operation["responses"])
    assert "/api/v1/allergens" in paths
