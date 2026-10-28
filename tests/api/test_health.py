import signal
from unittest.mock import Mock

import respx
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app, install_sigterm_hook
from app.routers.health import Lifecycle


def test_ac_01_1_live_returns_ok(client: TestClient) -> None:
    response = client.get("/health/live")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_ac_02_1_ready_returns_ready_after_startup(client: TestClient) -> None:
    response = client.get("/health/ready")
    assert response.status_code == 200
    assert response.json() == {"status": "ready"}


def test_ac_02_1_ready_returns_503_before_startup() -> None:
    client = TestClient(create_app(Settings()))  # no context manager: lifespan not run
    response = client.get("/health/ready")
    assert response.status_code == 503
    assert response.json() == {"status": "starting"}


def test_ac_02_2_ready_does_not_call_open_food_facts(
    client: TestClient, network_guard: respx.MockRouter
) -> None:
    off_route = network_guard.route(host__regex=r"openfoodfacts").mock(side_effect=AssertionError)
    response = client.get("/health/ready")
    assert response.status_code == 200
    assert not off_route.called
    assert network_guard.calls.call_count == 0


def test_ac_02_3_ready_returns_503_when_shutting_down(client: TestClient) -> None:
    client.app.state.lifecycle.shutting_down = True
    response = client.get("/health/ready")
    assert response.status_code == 503
    assert response.json() == {"status": "shutting_down"}


def test_ac_02_3_lifespan_shutdown_marks_shutting_down() -> None:
    app = create_app(Settings())
    with TestClient(app):
        assert app.state.lifecycle.shutting_down is False
    assert app.state.lifecycle.shutting_down is True


def test_ac_02_3_sigterm_switches_readiness_and_chains_previous_handler() -> None:
    previous = Mock()
    original = signal.signal(signal.SIGTERM, previous)
    try:
        lifecycle = Lifecycle(ready=True)
        restore = install_sigterm_hook(lifecycle)
        handler = signal.getsignal(signal.SIGTERM)
        assert handler is not previous

        handler(signal.SIGTERM, None)

        assert lifecycle.shutting_down is True
        previous.assert_called_once_with(signal.SIGTERM, None)
        restore()
        assert signal.getsignal(signal.SIGTERM) is previous
    finally:
        signal.signal(signal.SIGTERM, original)


def test_sigterm_hook_is_noop_without_python_handler() -> None:
    original = signal.signal(signal.SIGTERM, signal.SIG_DFL)
    try:
        restore = install_sigterm_hook(Lifecycle())
        assert signal.getsignal(signal.SIGTERM) is signal.SIG_DFL
        restore()
    finally:
        signal.signal(signal.SIGTERM, original)
