import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.config import Settings
from app.errors import AppError, ErrorCode
from app.main import create_app


class TeapotError(AppError):
    status_code = 418
    code = ErrorCode.HTTP_ERROR


@pytest.fixture
def app_with_test_routes() -> FastAPI:
    app = create_app(Settings())

    @app.get("/test/items/{item_id}")
    async def item(item_id: int) -> dict[str, int]:
        return {"item_id": item_id}

    @app.get("/test/boom")
    async def boom() -> None:
        raise RuntimeError("secret internal detail")

    @app.get("/test/domain-error")
    async def domain_error() -> None:
        raise TeapotError("short and stout", details={"spout": True}, headers={"X-Tea": "1"})

    return app


@pytest.fixture
def test_client(app_with_test_routes: FastAPI) -> TestClient:
    with TestClient(app_with_test_routes) as client:
        yield client


def test_ac_06_1_validation_error_format(test_client: TestClient) -> None:
    response = test_client.get("/test/items/abc")
    assert response.status_code == 422
    error = response.json()["error"]
    assert error["code"] == "VALIDATION_ERROR"
    assert isinstance(error["details"]["errors"], list)
    assert error["details"]["errors"][0]["loc"] == ["path", "item_id"]
    assert error["request_id"] == response.headers["X-Request-ID"]


def test_ac_06_2_unhandled_exception_returns_500_without_trace(
    test_client: TestClient, read_logs
) -> None:
    read_logs()
    response = test_client.get("/test/boom")
    assert response.status_code == 500
    body = response.json()
    assert body["error"]["code"] == "INTERNAL_ERROR"
    assert body["error"]["details"] == {}
    assert "Traceback" not in response.text
    assert "secret internal detail" not in response.text
    # Request ID and security headers are still set on the 500 response.
    assert body["error"]["request_id"] == response.headers["X-Request-ID"]
    assert "Content-Security-Policy" in response.headers

    logs = read_logs()
    error_log = next(line for line in logs if line["message"] == "unhandled exception")
    assert error_log["level"] == "ERROR"
    assert "Traceback" in error_log["exc_info"]
    assert "RuntimeError" in error_log["exc_info"]
    access = next(line for line in logs if line["message"] == "request completed")
    assert access["status_code"] == 500


def test_domain_error_uses_uniform_format(test_client: TestClient) -> None:
    response = test_client.get("/test/domain-error")
    assert response.status_code == 418
    assert response.headers["X-Tea"] == "1"
    assert response.json()["error"] == {
        "code": "HTTP_ERROR",
        "message": "short and stout",
        "details": {"spout": True},
        "request_id": response.headers["X-Request-ID"],
    }


def test_unknown_route_returns_not_found_in_error_format(test_client: TestClient) -> None:
    response = test_client.get("/no/such/page")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "NOT_FOUND"


def test_wrong_method_returns_method_not_allowed(test_client: TestClient) -> None:
    response = test_client.post("/health/live")
    assert response.status_code == 405
    assert response.json()["error"]["code"] == "METHOD_NOT_ALLOWED"
    assert "GET" in response.headers["Allow"]
