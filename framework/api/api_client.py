import httpx

from framework.reporting.reporter import log_step, record_status_code
from framework.utils.rate_limiter import AsyncRateLimiter


class ApiClient:
    """Thin httpx-based async REST client: base URL + shared client +
    header/auth injection, so product-specific endpoint modules don't
    each reimplement URL joining and default headers."""

    def __init__(
        self,
        base_url: str,
        timeout: float = 10.0,
        headers: dict = None,
        min_interval: float = 0.0,
        max_concurrent: int = 2,
    ):
        """min_interval: minimum seconds between one request starting and
        the next, enforced across all callers sharing this client.
        Defaults to 0 (no throttling). Set this when the target is a
        shared, rate-limited service (e.g. a public demo site) rather
        than one under test-owned control.

        max_concurrent: max requests in flight at once through this
        client. Kept low by default (2) — going fully async is for
        overlapping request latency, not for hammering a shared demo
        site with a burst of simultaneous connections.
        """
        self.base_url = base_url.rstrip("/")
        self._client = httpx.AsyncClient(timeout=timeout, headers=headers or {})
        self._rate_limiter = AsyncRateLimiter(max_concurrent=max_concurrent, min_interval=min_interval)

    def set_auth_header(self, token: str, scheme: str = "Bearer") -> None:
        self._client.headers["Authorization"] = f"{scheme} {token}"

    def _url(self, path: str) -> str:
        return f"{self.base_url}/{path.lstrip('/')}"

    async def _request(self, method: str, path: str, **kwargs) -> httpx.Response:
        async with self._rate_limiter:
            response = await self._client.request(method, self._url(path), **kwargs)
        log_step(f"{method} {path} -> {response.status_code}")
        record_status_code(response.status_code)
        return response

    async def get(self, path: str, **kwargs) -> httpx.Response:
        return await self._request("GET", path, **kwargs)

    async def post(self, path: str, **kwargs) -> httpx.Response:
        return await self._request("POST", path, **kwargs)

    async def put(self, path: str, **kwargs) -> httpx.Response:
        return await self._request("PUT", path, **kwargs)

    async def delete(self, path: str, **kwargs) -> httpx.Response:
        return await self._request("DELETE", path, **kwargs)

    async def aclose(self) -> None:
        await self._client.aclose()
