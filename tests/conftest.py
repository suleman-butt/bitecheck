import json
from collections.abc import Callable, Iterator
from pathlib import Path

import httpx
import pytest
import respx
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app
from app.off_client import Clock

FIXTURES = Path(__file__).parent / "fixtures" / "off"
OFF_HOST = "world.openfoodfacts.org"


class FakeClock:
    """Injectable monotonic clock (NFR-Q5): tests call advance() instead of sleeping."""

    def __init__(self, start: float = 1000.0) -> None:
        self.now = start

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds


def load_fixture(name: str) -> dict:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


@pytest.fixture(autouse=True)
def network_guard() -> Iterator[respx.MockRouter]:
    """NFR-Q4: every outgoing httpx call must be mocked; anything else fails the test."""
    with respx.mock(assert_all_called=False, assert_all_mocked=True) as router:
        yield router


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock()


@pytest.fixture
def off_api(network_guard: respx.MockRouter) -> Callable[..., respx.Route]:
    """Mock GET /api/v2/product/{barcode} on the production OFF host.

    off_api(barcode, "found_contains.json")         -> 200 with fixture body
    off_api(barcode, "not_found.json", status=404)  -> 404 with fixture body
    off_api(barcode, side_effect=httpx.ReadTimeout) -> raise
    """

    def mock(
        barcode: str,
        fixture: str | None = None,
        *,
        status: int = 200,
        side_effect: object = None,
        host: str = OFF_HOST,
    ) -> respx.Route:
        route = network_guard.get(host=host, path=f"/api/v2/product/{barcode}")
        if side_effect is not None:
            return route.mock(side_effect=side_effect)
        body = load_fixture(fixture) if fixture else {}
        return route.mock(return_value=httpx.Response(status, json=body))

    return mock


@pytest.fixture
def make_client() -> Iterator[Callable[..., TestClient]]:
    """Builds an app with Settings overrides (and optionally a clock) and runs its lifespan."""
    clients: list[TestClient] = []

    def factory(clock: Clock | None = None, **overrides: object) -> TestClient:
        settings = Settings(**overrides)
        app = create_app(settings, clock) if clock else create_app(settings)
        client = TestClient(app)
        client.__enter__()
        clients.append(client)
        return client

    yield factory
    for client in clients:
        client.__exit__(None, None, None)


@pytest.fixture
def client(make_client: Callable[..., TestClient], clock: FakeClock) -> TestClient:
    return make_client(clock=clock, off_base_url=f"https://{OFF_HOST}")


@pytest.fixture
def read_logs(capsys: pytest.CaptureFixture[str]) -> Callable[[], list[dict]]:
    """Returns the JSON log lines written to stdout since the last call."""

    def read() -> list[dict]:
        out = capsys.readouterr().out
        return [json.loads(line) for line in out.splitlines() if line.strip()]

    return read
