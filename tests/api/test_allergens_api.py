import respx
from fastapi.testclient import TestClient

from app.allergens import ALLERGENS


def test_ac_04_1_lists_the_14_allergens_in_table_order(
    client: TestClient, network_guard: respx.MockRouter
) -> None:
    response = client.get("/api/v1/allergens")
    assert response.status_code == 200
    body = response.json()
    assert body["source"] == "Regulation (EU) No 1169/2011, Annex II"
    assert len(body["items"]) == 14
    assert body["items"][0] == {"id": "gluten", "label": "Cereals containing gluten"}
    assert [item["id"] for item in body["items"]] == [a.id for a in ALLERGENS]
    assert network_guard.calls.call_count == 0  # smoke-test endpoint: no external dependency
