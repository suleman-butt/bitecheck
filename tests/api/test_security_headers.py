import pytest
from fastapi.testclient import TestClient

EXPECTED_HEADERS = {
    "Content-Security-Policy": (
        "default-src 'self'; img-src 'self' https://images.openfoodfacts.org data: blob:; "
        "media-src 'self' blob:; connect-src 'self'; style-src 'self'; script-src 'self'; "
        "frame-ancestors 'none'"
    ),
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "Permissions-Policy": "camera=(self), geolocation=(), microphone=()",
}


@pytest.mark.parametrize(
    "path", ["/", "/api/v1/allergens", "/version", "/health/live", "/does-not-exist"]
)
def test_ac_08_1_security_headers_on_every_response(client: TestClient, path: str) -> None:
    response = client.get(path)
    for name, value in EXPECTED_HEADERS.items():
        assert response.headers[name] == value


def test_ac_08_1_index_is_html(client: TestClient) -> None:
    response = client.get("/")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
