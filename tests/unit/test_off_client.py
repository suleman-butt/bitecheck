import base64
from collections.abc import AsyncIterator, Callable

import httpx
import pytest
import respx

from app.config import Settings
from app.errors import ProductNotFoundError, UpstreamUnavailableError
from app.off_client import FIELDS, OpenFoodFactsClient, TokenBucket, build_http_client
from tests.conftest import OFF_HOST, FakeClock

NUTELLA = "3017624010701"
OAT_BAR = "96385074"
UPC = "036000291452"


@pytest.fixture
def settings() -> Settings:
    return Settings(
        off_base_url=f"https://{OFF_HOST}",
        app_version="1.2.3",
        off_contact_email="team@example.org",
        off_basic_auth="",
    )


@pytest.fixture
async def http(settings: Settings) -> AsyncIterator[httpx.AsyncClient]:
    async with build_http_client(settings) as client:
        yield client


@pytest.fixture
def make_off(
    http: httpx.AsyncClient, settings: Settings, clock: FakeClock
) -> Callable[..., OpenFoodFactsClient]:
    def factory(**overrides: object) -> OpenFoodFactsClient:
        return OpenFoodFactsClient(http, settings.model_copy(update=overrides), clock)

    return factory


@pytest.fixture
def off(make_off: Callable[..., OpenFoodFactsClient]) -> OpenFoodFactsClient:
    return make_off()


# --- request (§8.1) --------------------------------------------------------------


async def test_request_has_fields_user_agent_and_no_auth_by_default(off, off_api) -> None:
    route = off_api(NUTELLA, "found_contains.json")
    await off.get_product(NUTELLA)
    request = route.calls.last.request
    assert request.url.path == f"/api/v2/product/{NUTELLA}"
    assert request.url.params["fields"] == FIELDS
    assert request.headers["User-Agent"] == "BiteCheck/1.2.3 (team@example.org)"
    assert "Authorization" not in request.headers


async def test_basic_auth_is_sent_when_configured(off_api, clock) -> None:
    staging = Settings(off_base_url="https://world.openfoodfacts.net", off_basic_auth="off:off")
    route = off_api(NUTELLA, "found_contains.json", host="world.openfoodfacts.net")
    async with build_http_client(staging) as http:
        await OpenFoodFactsClient(http, staging, clock).get_product(NUTELLA)
    expected = "Basic " + base64.b64encode(b"off:off").decode()
    assert route.calls.last.request.headers["Authorization"] == expected


def test_timeout_comes_from_settings(settings) -> None:
    client = build_http_client(settings.model_copy(update={"off_timeout_seconds": 1.5}))
    assert client.timeout.connect == 1.5
    assert client.timeout.read == 1.5


# --- results ---------------------------------------------------------------------


async def test_ac_05_1_found_product_is_normalised(off, off_api) -> None:
    off_api(NUTELLA, "found_contains.json")
    result = await off.get_product(NUTELLA)
    assert result.product.name == "Nutella"
    assert result.product.allergens == ["soybeans", "milk", "nuts"]
    assert (result.cache_hit, result.stale) == (False, False)


@pytest.mark.parametrize("status", [200, 404])
async def test_ac_05_6_status_0_or_http_404_is_not_found(off, off_api, status) -> None:
    off_api(NUTELLA, "not_found.json", status=status)
    with pytest.raises(ProductNotFoundError) as exc_info:
        await off.get_product(NUTELLA)
    assert exc_info.value.details == {
        "add_product_url": (
            f"https://world.openfoodfacts.org/cgi/product.pl?type=add&code={NUTELLA}"
        )
    }


@pytest.mark.parametrize(
    "side_effect",
    [
        httpx.ReadTimeout("read timed out"),
        httpx.ConnectTimeout("connect timed out"),
        httpx.ConnectError("refused"),
        httpx.Response(500),
        httpx.Response(502),
        httpx.Response(429),
        httpx.Response(401),
        httpx.Response(200, text="<html>not json</html>"),
        httpx.Response(200, json=["not", "a", "dict"]),
        httpx.Response(200, json={"status": 1}),  # product missing
        httpx.Response(200, json={"status": "weird"}),
    ],
)
async def test_ac_05_7_upstream_failure_without_cache_is_unavailable(
    off, off_api, side_effect
) -> None:
    off_api(NUTELLA, side_effect=side_effect)
    with pytest.raises(UpstreamUnavailableError) as exc_info:
        await off.get_product(NUTELLA)
    assert exc_info.value.headers == {"Retry-After": "30"}


# --- cache (§8.2) ----------------------------------------------------------------


async def test_ac_05_9_second_lookup_within_ttl_is_cached(off, off_api, clock) -> None:
    route = off_api(NUTELLA, "found_contains.json")
    await off.get_product(NUTELLA)
    clock.advance(86399)
    result = await off.get_product(NUTELLA)
    assert route.call_count == 1
    assert (result.cache_hit, result.stale) == (True, False)


async def test_found_entry_expires_after_ttl(off, off_api, clock) -> None:
    route = off_api(NUTELLA, "found_contains.json")
    await off.get_product(NUTELLA)
    clock.advance(86401)
    result = await off.get_product(NUTELLA)
    assert route.call_count == 2
    assert result.cache_hit is False


async def test_not_found_is_cached_for_one_hour(off, off_api, clock) -> None:
    route = off_api(NUTELLA, "not_found.json", status=404)
    for _ in range(2):
        with pytest.raises(ProductNotFoundError):
            await off.get_product(NUTELLA)
    assert route.call_count == 1
    clock.advance(3601)
    with pytest.raises(ProductNotFoundError):
        await off.get_product(NUTELLA)
    assert route.call_count == 2


async def test_ac_05_8_expired_entry_is_served_stale_on_upstream_error(
    off, off_api, network_guard, clock
) -> None:
    off_api(NUTELLA, "found_contains.json")
    await off.get_product(NUTELLA)
    clock.advance(86401)
    network_guard.routes.clear()
    off_api(NUTELLA, side_effect=httpx.ReadTimeout("slow"))
    result = await off.get_product(NUTELLA)
    assert result.product.name == "Nutella"
    assert (result.cache_hit, result.stale) == (True, True)


async def test_failed_upstream_responses_are_not_cached(off, off_api, network_guard) -> None:
    off_api(NUTELLA, side_effect=httpx.Response(500))
    with pytest.raises(UpstreamUnavailableError):
        await off.get_product(NUTELLA)
    network_guard.routes.clear()
    route = off_api(NUTELLA, "found_contains.json")
    assert (await off.get_product(NUTELLA)).cache_hit is False
    assert route.call_count == 1


async def test_cache_is_limited_to_max_entries(make_off, off_api) -> None:
    off = make_off(cache_max_entries=1)
    nutella = off_api(NUTELLA, "found_contains.json")
    off_api(OAT_BAR, "found_traces.json")
    await off.get_product(NUTELLA)
    await off.get_product(OAT_BAR)  # evicts NUTELLA
    await off.get_product(NUTELLA)
    assert nutella.call_count == 2


# --- rate limiter (§8.4) ---------------------------------------------------------


async def test_ac_12_3_third_uncached_call_in_a_minute_is_rejected_without_http(
    make_off, off_api
) -> None:
    off = make_off(off_max_requests_per_minute=2)
    routes = [
        off_api(NUTELLA, "found_contains.json"),
        off_api(OAT_BAR, "found_traces.json"),
        off_api(UPC, "found_unknown_tags.json"),
    ]
    await off.get_product(NUTELLA)
    await off.get_product(OAT_BAR)
    with pytest.raises(UpstreamUnavailableError):
        await off.get_product(UPC)
    assert [route.call_count for route in routes] == [1, 1, 0]


async def test_cache_hits_do_not_use_tokens(make_off, off_api) -> None:
    off = make_off(off_max_requests_per_minute=1)
    off_api(NUTELLA, "found_contains.json")
    for _ in range(5):
        await off.get_product(NUTELLA)


async def test_rate_limited_lookup_serves_stale_entry(make_off, off_api, clock) -> None:
    off = make_off(off_max_requests_per_minute=1)
    route = off_api(NUTELLA, "found_contains.json")
    await off.get_product(NUTELLA)
    clock.advance(86401)  # entry expired; bucket refilled to 1 token...
    off_api(OAT_BAR, "found_traces.json")
    await off.get_product(OAT_BAR)  # ...which this call uses
    result = await off.get_product(NUTELLA)
    assert result.stale is True
    assert route.call_count == 1


def test_token_bucket_refills_over_time() -> None:
    clock = FakeClock()
    bucket = TokenBucket(per_minute=6, clock=clock)
    assert [bucket.try_acquire() for _ in range(7)] == [True] * 6 + [False]
    clock.advance(10)  # 6 per minute -> 1 token per 10 s
    assert bucket.try_acquire() is True
    assert bucket.try_acquire() is False
    clock.advance(3600)  # never more than the capacity
    assert [bucket.try_acquire() for _ in range(7)] == [True] * 6 + [False]


def test_token_bucket_ignores_clock_going_backwards() -> None:
    clock = FakeClock()
    bucket = TokenBucket(per_minute=1, clock=clock)
    assert bucket.try_acquire() is True
    clock.advance(-100)
    assert bucket.try_acquire() is False


# --- logging (AC-07.4) -----------------------------------------------------------


async def test_ac_07_4_upstream_calls_are_logged(off, off_api, read_logs) -> None:
    off_api(NUTELLA, "found_contains.json")
    read_logs()
    await off.get_product(NUTELLA)
    await off.get_product(NUTELLA)
    lines = [line for line in read_logs() if line.get("upstream") == "openfoodfacts"]
    assert len(lines) == 2
    call, hit = lines
    assert call["level"] == "INFO"
    assert call["upstream_status"] == 200
    assert isinstance(call["upstream_duration_ms"], float | int)
    assert call["cache_hit"] is False
    assert call["outcome"] == "found"
    assert call["barcode"] == NUTELLA
    assert hit["cache_hit"] is True
    assert hit["upstream_status"] is None


async def test_ac_07_4_rate_limited_and_failed_calls_are_logged(
    make_off, off_api, read_logs
) -> None:
    off = make_off(off_max_requests_per_minute=1)
    off_api(NUTELLA, side_effect=httpx.Response(503))
    read_logs()
    for _ in range(2):
        with pytest.raises(UpstreamUnavailableError):
            await off.get_product(NUTELLA)
    lines = [line for line in read_logs() if line.get("upstream") == "openfoodfacts"]
    assert [(line["outcome"], line["upstream_status"]) for line in lines] == [
        ("error", 503),
        ("rate_limited", None),
    ]


def test_network_guard_blocks_unmocked_calls(network_guard: respx.MockRouter) -> None:
    with pytest.raises(respx.models.AllMockedAssertionError):
        httpx.get("https://example.org/")
