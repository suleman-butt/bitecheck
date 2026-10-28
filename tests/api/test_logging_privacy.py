import logging
import uuid
from collections.abc import Callable
from datetime import datetime

from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


def _access_lines(logs: list[dict]) -> list[dict]:
    return [line for line in logs if line.get("logger") == "bitecheck.access"]


def test_ac_07_1_request_id_is_echoed(client: TestClient) -> None:
    response = client.get("/version", headers={"X-Request-ID": "my-trace-123"})
    assert response.headers["X-Request-ID"] == "my-trace-123"


def test_ac_07_1_request_id_is_generated_as_uuid4(client: TestClient) -> None:
    response = client.get("/version")
    assert uuid.UUID(response.headers["X-Request-ID"]).version == 4


def test_ac_07_1_unsafe_request_id_is_replaced(client: TestClient) -> None:
    response = client.get("/version", headers={"X-Request-ID": "bad id\twith spaces"})
    assert uuid.UUID(response.headers["X-Request-ID"]).version == 4


def test_ac_07_2_one_json_access_line_per_request(client: TestClient, read_logs) -> None:
    read_logs()
    response = client.get("/version", headers={"X-Request-ID": "req-1"})
    lines = _access_lines(read_logs())
    assert len(lines) == 1
    line = lines[0]
    assert line["level"] == "INFO"
    assert line["message"] == "request completed"
    assert line["request_id"] == "req-1"
    assert line["method"] == "GET"
    assert line["route"] == "/version"
    assert line["status_code"] == response.status_code == 200
    assert isinstance(line["duration_ms"], float | int)
    assert datetime.fromisoformat(line["timestamp"]).utcoffset().total_seconds() == 0


def test_ac_07_2_route_is_the_template_not_the_path(read_logs) -> None:
    app = create_app(Settings())

    @app.get("/test/items/{item_id}")
    async def item(item_id: int) -> dict[str, int]:
        return {"item_id": item_id}

    with TestClient(app) as client:
        read_logs()
        client.get("/test/items/42")
        lines = _access_lines(read_logs())
    assert lines[0]["route"] == "/test/items/{item_id}"


def test_ac_07_3_logs_never_contain_query_or_allergens(client: TestClient, capsys) -> None:
    capsys.readouterr()
    client.get("/version?allergens=milk")
    client.get("/not-a-route?allergens=milk")
    client.get("/health/ready?allergens=milk")
    out = capsys.readouterr().out
    assert out  # something was logged
    assert "milk" not in out
    assert "allergens" not in out


def test_ac_07_3_product_lookup_logs_contain_no_allergens(
    client: TestClient, off_api, capsys
) -> None:
    off_api("3017624010701", "found_contains.json")
    capsys.readouterr()
    client.get("/api/v1/products/3017624010701?allergens=milk")
    client.get("/api/v1/products/3017624010701?allergens=milk,chocolate")  # 400
    out = capsys.readouterr().out
    assert '"route": "/api/v1/products/{barcode}"' in out
    assert "milk" not in out
    assert "allergens=" not in out


def test_ac_07_5_health_requests_are_not_logged_at_info(client: TestClient, read_logs) -> None:
    read_logs()
    client.get("/health/live")
    client.get("/health/ready")
    assert _access_lines(read_logs()) == []


def test_ac_07_5_health_requests_are_logged_at_debug(
    make_client: Callable[..., TestClient], read_logs
) -> None:
    client = make_client(log_level="DEBUG")
    read_logs()
    client.get("/health/live")
    lines = _access_lines(read_logs())
    assert [line["level"] for line in lines] == ["DEBUG"]
    assert lines[0]["route"] == "/health/live"
    logging.getLogger().setLevel(logging.INFO)


def test_uvicorn_access_log_is_disabled(client: TestClient) -> None:
    # Uvicorn's access log would include query strings (AC-07.3).
    assert logging.getLogger("uvicorn.access").disabled is True
