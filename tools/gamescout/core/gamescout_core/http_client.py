"""Async HTTP client with rate limiting, caching, and retry logic."""

import asyncio
import hashlib
import json
import sys
import time
from pathlib import Path
from typing import Any

import aiofiles
import httpx

from .config import get_cache_dir

# Default cache TTL in seconds (1 hour)
DEFAULT_CACHE_TTL = 3600

# Default rate limits (requests per second) per domain
DEFAULT_RATE_LIMITS = {
    "api.sketchfab.com": 2.0,
    "www.turbosquid.com": 1.0,
    "www.cgtrader.com": 1.0,
    "freesound.org": 2.0,
    "api.openai.com": 10.0,
}

# Default timeout in seconds
DEFAULT_TIMEOUT = 30.0

# Maximum retry attempts
MAX_RETRIES = 3

# Base delay for exponential backoff (seconds)
BASE_RETRY_DELAY = 1.0


class RateLimiter:
    """Simple rate limiter using token bucket algorithm."""

    def __init__(self, rate: float = 1.0):
        """
        Initialize rate limiter.

        Args:
            rate: Maximum requests per second
        """
        self.rate = rate
        self.tokens = rate
        self.last_update = time.monotonic()
        self._lock = asyncio.Lock()

    async def acquire(self) -> None:
        """Wait until a request can be made."""
        async with self._lock:
            now = time.monotonic()
            time_passed = now - self.last_update
            self.tokens = min(self.rate, self.tokens + time_passed * self.rate)
            self.last_update = now

            if self.tokens < 1:
                wait_time = (1 - self.tokens) / self.rate
                await asyncio.sleep(wait_time)
                self.tokens = 0
            else:
                self.tokens -= 1


class CacheEntry:
    """Represents a cached response."""

    def __init__(self, data: Any, timestamp: float, ttl: float):
        self.data = data
        self.timestamp = timestamp
        self.ttl = ttl

    def is_valid(self) -> bool:
        """Check if the cache entry is still valid."""
        return time.time() - self.timestamp < self.ttl

    def to_dict(self) -> dict:
        """Serialize cache entry to dictionary."""
        return {
            "data": self.data,
            "timestamp": self.timestamp,
            "ttl": self.ttl,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "CacheEntry":
        """Deserialize cache entry from dictionary."""
        return cls(
            data=d["data"],
            timestamp=d["timestamp"],
            ttl=d["ttl"],
        )


class AsyncHttpClient:
    """Async HTTP client with rate limiting, caching, and retries."""

    def __init__(
        self,
        cache_ttl: float = DEFAULT_CACHE_TTL,
        timeout: float = DEFAULT_TIMEOUT,
        rate_limits: dict[str, float] | None = None,
        enable_cache: bool = True,
    ):
        """
        Initialize the HTTP client.

        Args:
            cache_ttl: Cache time-to-live in seconds
            timeout: Request timeout in seconds
            rate_limits: Dictionary of domain -> requests per second
            enable_cache: Whether to enable file-based caching
        """
        self.cache_ttl = cache_ttl
        self.timeout = timeout
        self.enable_cache = enable_cache
        self._rate_limits = {**DEFAULT_RATE_LIMITS, **(rate_limits or {})}
        self._rate_limiters: dict[str, RateLimiter] = {}
        self._client: httpx.AsyncClient | None = None
        self._memory_cache: dict[str, CacheEntry] = {}

    async def __aenter__(self) -> "AsyncHttpClient":
        """Enter async context."""
        await self._ensure_client()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        """Exit async context."""
        await self.close()

    async def _ensure_client(self) -> None:
        """Ensure HTTP client is initialized."""
        if self._client is None:
            self._client = httpx.AsyncClient(
                timeout=httpx.Timeout(self.timeout),
                follow_redirects=True,
                headers={
                    "User-Agent": "GameScout/0.1.0 (https://github.com/gamescout)",
                },
            )

    async def close(self) -> None:
        """Close the HTTP client."""
        if self._client is not None:
            await self._client.aclose()
            self._client = None

    def _get_rate_limiter(self, domain: str) -> RateLimiter:
        """Get or create rate limiter for a domain."""
        if domain not in self._rate_limiters:
            rate = self._rate_limits.get(domain, 2.0)
            self._rate_limiters[domain] = RateLimiter(rate)
        return self._rate_limiters[domain]

    def _get_cache_key(self, url: str, params: dict | None = None) -> str:
        """Generate cache key from URL and parameters."""
        key_data = url
        if params:
            key_data += json.dumps(params, sort_keys=True)
        return hashlib.sha256(key_data.encode()).hexdigest()

    def _get_cache_path(self, cache_key: str) -> Path:
        """Get file path for cache entry."""
        cache_dir = get_cache_dir()
        return cache_dir / f"{cache_key}.json"

    async def _load_from_cache(self, cache_key: str) -> Any | None:
        """Load data from cache if valid."""
        if not self.enable_cache:
            return None

        # Check memory cache first
        if cache_key in self._memory_cache:
            entry = self._memory_cache[cache_key]
            if entry.is_valid():
                return entry.data
            else:
                del self._memory_cache[cache_key]

        # Check file cache
        cache_path = self._get_cache_path(cache_key)
        if not cache_path.exists():
            return None

        try:
            async with aiofiles.open(cache_path, "r", encoding="utf-8") as f:
                content = await f.read()
                data = json.loads(content)
                entry = CacheEntry.from_dict(data)

                if entry.is_valid():
                    # Store in memory cache for faster access
                    self._memory_cache[cache_key] = entry
                    return entry.data
                else:
                    # Remove expired cache file
                    cache_path.unlink(missing_ok=True)
                    return None

        except (json.JSONDecodeError, KeyError, OSError) as e:
            print(f"Cache read error: {e}", file=sys.stderr)
            return None

    async def _save_to_cache(self, cache_key: str, data: Any) -> None:
        """Save data to cache."""
        if not self.enable_cache:
            return

        entry = CacheEntry(data=data, timestamp=time.time(), ttl=self.cache_ttl)

        # Save to memory cache
        self._memory_cache[cache_key] = entry

        # Save to file cache
        cache_path = self._get_cache_path(cache_key)
        try:
            async with aiofiles.open(cache_path, "w", encoding="utf-8") as f:
                await f.write(json.dumps(entry.to_dict()))
        except OSError as e:
            print(f"Cache write error: {e}", file=sys.stderr)

    async def get(
        self,
        url: str,
        params: dict | None = None,
        headers: dict | None = None,
        use_cache: bool = True,
    ) -> httpx.Response:
        """
        Make a GET request with rate limiting, caching, and retries.

        Args:
            url: URL to request
            params: Query parameters
            headers: Additional headers
            use_cache: Whether to use caching for this request

        Returns:
            HTTP response

        Raises:
            httpx.HTTPError: If request fails after all retries
        """
        await self._ensure_client()

        # Extract domain for rate limiting
        domain = httpx.URL(url).host

        # Check cache
        if use_cache:
            cache_key = self._get_cache_key(url, params)
            cached = await self._load_from_cache(cache_key)
            if cached is not None:
                # Return a mock response with cached data
                return _CachedResponse(cached)

        # Apply rate limiting
        rate_limiter = self._get_rate_limiter(domain)

        # Retry loop with exponential backoff
        last_error: Exception | None = None
        for attempt in range(MAX_RETRIES):
            try:
                await rate_limiter.acquire()
                response = await self._client.get(url, params=params, headers=headers)
                response.raise_for_status()

                # Cache successful response
                if use_cache:
                    try:
                        json_data = response.json()
                        await self._save_to_cache(cache_key, json_data)
                    except json.JSONDecodeError:
                        pass  # Don't cache non-JSON responses

                return response

            except httpx.HTTPStatusError as e:
                last_error = e
                # Don't retry client errors (4xx) except 429 (rate limited)
                if 400 <= e.response.status_code < 500 and e.response.status_code != 429:
                    raise
                # Calculate backoff delay
                delay = BASE_RETRY_DELAY * (2**attempt)
                if attempt < MAX_RETRIES - 1:
                    print(f"Request failed (attempt {attempt + 1}), retrying in {delay}s...", file=sys.stderr)
                    await asyncio.sleep(delay)

            except (httpx.ConnectError, httpx.ReadTimeout, httpx.ConnectTimeout) as e:
                last_error = e
                delay = BASE_RETRY_DELAY * (2**attempt)
                if attempt < MAX_RETRIES - 1:
                    print(f"Connection error (attempt {attempt + 1}), retrying in {delay}s...", file=sys.stderr)
                    await asyncio.sleep(delay)

        # All retries exhausted
        if last_error:
            raise last_error
        raise httpx.HTTPError(f"Request to {url} failed after {MAX_RETRIES} attempts")

    async def get_json(
        self,
        url: str,
        params: dict | None = None,
        headers: dict | None = None,
        use_cache: bool = True,
    ) -> Any:
        """
        Make a GET request and return JSON data.

        Args:
            url: URL to request
            params: Query parameters
            headers: Additional headers
            use_cache: Whether to use caching for this request

        Returns:
            Parsed JSON data
        """
        response = await self.get(url, params=params, headers=headers, use_cache=use_cache)
        if isinstance(response, _CachedResponse):
            return response.data
        return response.json()

    async def post(
        self,
        url: str,
        json_data: dict | None = None,
        data: dict | None = None,
        headers: dict | None = None,
    ) -> httpx.Response:
        """
        Make a POST request with rate limiting and retries.

        Args:
            url: URL to request
            json_data: JSON body
            data: Form data
            headers: Additional headers

        Returns:
            HTTP response
        """
        await self._ensure_client()

        domain = httpx.URL(url).host
        rate_limiter = self._get_rate_limiter(domain)

        last_error: Exception | None = None
        for attempt in range(MAX_RETRIES):
            try:
                await rate_limiter.acquire()
                response = await self._client.post(
                    url,
                    json=json_data,
                    data=data,
                    headers=headers,
                )
                response.raise_for_status()
                return response

            except httpx.HTTPStatusError as e:
                last_error = e
                if 400 <= e.response.status_code < 500 and e.response.status_code != 429:
                    raise
                delay = BASE_RETRY_DELAY * (2**attempt)
                if attempt < MAX_RETRIES - 1:
                    await asyncio.sleep(delay)

            except (httpx.ConnectError, httpx.ReadTimeout, httpx.ConnectTimeout) as e:
                last_error = e
                delay = BASE_RETRY_DELAY * (2**attempt)
                if attempt < MAX_RETRIES - 1:
                    await asyncio.sleep(delay)

        if last_error:
            raise last_error
        raise httpx.HTTPError(f"Request to {url} failed after {MAX_RETRIES} attempts")

    def clear_cache(self) -> int:
        """
        Clear all cached data.

        Returns:
            Number of cache entries cleared
        """
        count = len(self._memory_cache)
        self._memory_cache.clear()

        # Clear file cache
        cache_dir = get_cache_dir()
        for cache_file in cache_dir.glob("*.json"):
            try:
                cache_file.unlink()
                count += 1
            except OSError:
                pass

        return count


class _CachedResponse:
    """Mock response object for cached data."""

    def __init__(self, data: Any):
        self.data = data
        self.status_code = 200

    def json(self) -> Any:
        return self.data

    @property
    def text(self) -> str:
        return json.dumps(self.data)
