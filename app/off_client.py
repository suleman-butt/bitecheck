"""Open Food Facts client with cache, stale-if-error and outbound rate limit (SPEC-01 §8)."""

import functools
import logging
import ssl
import time
from collections.abc import Callable
from dataclasses import dataclass

import httpx
from cachetools import LRUCache, TLRUCache

from app.config import Settings
from app.errors import ProductNotFoundError, UpstreamUnavailableError
from app.models import Product
from app.normalise import normalise_product

logger = logging.getLogger("bitecheck.off_client")

FIELDS = (
    "code,product_name,brands,quantity,image_front_small_url,nutriscore_grade,"
    "ingredients_text,allergens_tags,traces_tags,ingredients_analysis_tags"
)
UPSTREAM = "openfoodfacts"

Clock = Callable[[], float]


class TokenBucket:
    """Per-pod outbound limit. Refills continuously; never waits (§8.4)."""

    def __init__(self, per_minute: int, clock: Clock) -> None:
        self.capacity = float(per_minute)
        self._refill_per_second = per_minute / 60.0
        self._clock = clock
        self._tokens = self.capacity
        self._updated = clock()

    def try_acquire(self) -> bool:
        now = self._clock()
        elapsed = max(0.0, now - self._updated)
        self._tokens = min(self.capacity, self._tokens + elapsed * self._refill_per_second)
        self._updated = now
        if self._tokens >= 1:
            self._tokens -= 1
            return True
        return False


@dataclass(frozen=True)
class _CacheEntry:
    product: Product | None  # None = Open Food Facts does not know the barcode


@dataclass(frozen=True)
class LookupResult:
    product: Product
    cache_hit: bool
    stale: bool


class _UpstreamFailure(Exception):
    """Timeout, network error, 429, 5xx, unexpected body, or no rate-limit token."""


@functools.cache
def _ssl_context() -> ssl.SSLContext:
    # Loading the CA bundle takes ~0.3 s; build it once per process, not once per client.
    return httpx.create_ssl_context()


def build_http_client(settings: Settings) -> httpx.AsyncClient:
    """One shared client per process. httpx does not retry by default (§8.1: no retries)."""
    return httpx.AsyncClient(
        base_url=settings.off_base_url,
        verify=_ssl_context(),
        timeout=httpx.Timeout(settings.off_timeout_seconds),
        headers={"User-Agent": f"BiteCheck/{settings.app_version} ({settings.off_contact_email})"},
        auth=settings.off_auth,
    )


class OpenFoodFactsClient:
    def __init__(
        self, http: httpx.AsyncClient, settings: Settings, clock: Clock = time.monotonic
    ) -> None:
        found_ttl = settings.cache_ttl_seconds
        not_found_ttl = settings.cache_not_found_ttl_seconds

        def time_to_use(_key: str, entry: _CacheEntry, now: float) -> float:
            return now + (found_ttl if entry.product is not None else not_found_ttl)

        self._http = http
        # Fresh entries with a per-entry TTL; keyed by the *requested* barcode.
        self._cache: TLRUCache[str, _CacheEntry] = TLRUCache(
            maxsize=settings.cache_max_entries, ttu=time_to_use, timer=clock
        )
        # Last known good product per barcode, served only when upstream fails.
        self._stale: LRUCache[str, Product] = LRUCache(maxsize=settings.cache_max_entries)
        self._limiter = TokenBucket(settings.off_max_requests_per_minute, clock)

    async def get_product(self, barcode: str) -> LookupResult:
        """Raises ProductNotFoundError or UpstreamUnavailableError."""
        entry = self._cache.get(barcode)
        if entry is not None:
            self._log(barcode, cache_hit=True, outcome="cached")
            if entry.product is None:
                raise ProductNotFoundError(barcode)
            return LookupResult(entry.product, cache_hit=True, stale=False)

        try:
            product = await self._fetch(barcode)
        except _UpstreamFailure:
            stale = self._stale.get(barcode)
            if stale is None:
                raise UpstreamUnavailableError() from None
            self._log(barcode, cache_hit=True, outcome="stale")
            return LookupResult(stale, cache_hit=True, stale=True)

        self._cache[barcode] = _CacheEntry(product)
        if product is None:
            raise ProductNotFoundError(barcode)
        self._stale[barcode] = product
        return LookupResult(product, cache_hit=False, stale=False)

    async def _fetch(self, barcode: str) -> Product | None:
        """The normalised product, or None if Open Food Facts does not know it."""
        if not self._limiter.try_acquire():
            self._log(barcode, cache_hit=False, outcome="rate_limited")
            raise _UpstreamFailure

        start = time.perf_counter()
        status: int | None = None
        outcome = "error"
        try:
            response = await self._http.get(f"/api/v2/product/{barcode}", params={"fields": FIELDS})
            status = response.status_code
            if status == 404:
                outcome = "not_found"
                return None
            if status != 200:
                raise _UpstreamFailure
            data = response.json()
            if not isinstance(data, dict):
                raise _UpstreamFailure
            if data.get("status") == 0:
                outcome = "not_found"
                return None
            if data.get("status") == 1 and isinstance(data.get("product"), dict):
                outcome = "found"
                return normalise_product(data["product"], barcode)
            raise _UpstreamFailure
        except (httpx.HTTPError, ValueError) as exc:  # ValueError: invalid JSON
            raise _UpstreamFailure from exc
        finally:
            self._log(
                barcode,
                cache_hit=False,
                outcome=outcome,
                upstream_status=status,
                upstream_duration_ms=round((time.perf_counter() - start) * 1000, 2),
            )

    def _log(
        self,
        barcode: str,
        *,
        cache_hit: bool,
        outcome: str,
        upstream_status: int | None = None,
        upstream_duration_ms: float | None = None,
    ) -> None:
        logger.info(
            "open food facts lookup",
            extra={
                "upstream": UPSTREAM,
                "barcode": barcode,
                "cache_hit": cache_hit,
                "outcome": outcome,
                "upstream_status": upstream_status,
                "upstream_duration_ms": upstream_duration_ms,
            },
        )
