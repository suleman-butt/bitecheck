from collections.abc import Callable

import pytest
from fastapi.testclient import TestClient

from app.middleware import DOCS_CSP, STRICT_CSP


def test_ac_03_1_version_reports_build_metadata(make_client: Callable[..., TestClient]) -> None:
    client = make_client(
        app_version="1.0.0",
        git_commit_sha="abc1234",
        build_time="2026-10-28T12:00:00Z",
        app_env="staging",
    )
    response = client.get("/version")
    assert response.status_code == 200
    assert response.json() == {
        "service": "bitecheck",
        "version": "1.0.0",
        "commit_sha": "abc1234",
        "build_time": "2026-10-28T12:00:00Z",
        "environment": "staging",
    }


def test_ac_03_2_version_defaults(
    monkeypatch: pytest.MonkeyPatch, make_client: Callable[..., TestClient]
) -> None:
    for name in ("APP_VERSION", "GIT_COMMIT_SHA", "BUILD_TIME", "APP_ENV"):
        monkeypatch.delenv(name, raising=False)
    response = make_client().get("/version")
    assert response.json() == {
        "service": "bitecheck",
        "version": "0.0.0-dev",
        "commit_sha": "unknown",
        "build_time": "unknown",
        "environment": "local",
    }


def test_ac_09_1_openapi_title_and_version(make_client: Callable[..., TestClient]) -> None:
    client = make_client(app_version="1.2.3")
    response = client.get("/openapi.json")
    assert response.status_code == 200
    info = response.json()["info"]
    assert info["title"] == "BiteCheck API"
    assert info["version"] == "1.2.3"
    assert response.headers["Content-Security-Policy"] == STRICT_CSP


def test_ac_09_1_swagger_ui_has_relaxed_csp_only_on_docs(client: TestClient) -> None:
    response = client.get("/docs")
    assert response.status_code == 200
    assert "swagger-ui" in response.text
    assert response.headers["Content-Security-Policy"] == DOCS_CSP
    assert client.get("/version").headers["Content-Security-Policy"] == STRICT_CSP
