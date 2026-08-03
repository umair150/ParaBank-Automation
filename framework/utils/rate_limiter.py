import asyncio
import time

# Process-wide (not per-instance) pacing clock. A fresh AsyncRateLimiter
# is created for every ApiClient, which in turn is recreated per test
# via a function-scoped fixture — if the "last request" timestamp lived
# on the instance, pacing would silently reset at every test boundary
# and only ever throttle calls *within* one test, not the suite as a
# whole. Plain module-level state (not an asyncio.Lock/Semaphore) is
# used here deliberately so it survives pytest-asyncio giving each test
# its own event loop — only one loop is ever actually running at a
# time, so no cross-loop synchronization primitive is needed for it.
_last_request_started_at: float | None = None


class AsyncRateLimiter:
    """Bounds how a shared async client hits a rate-limited target: at
    most `max_concurrent` requests in flight at once, and at least
    `min_interval` seconds between one request starting and the next
    starting anywhere in the process — across every AsyncRateLimiter
    instance and every test, not just calls sharing one instance.

    Used as an async context manager around a single request:

        async with rate_limiter:
            response = await client.get(...)
    """

    def __init__(self, max_concurrent: int = 2, min_interval: float = 0.0):
        self._semaphore = asyncio.Semaphore(max_concurrent)
        self._min_interval = min_interval
        self._lock = asyncio.Lock()

    async def __aenter__(self):
        global _last_request_started_at
        await self._semaphore.acquire()
        async with self._lock:
            if _last_request_started_at is not None and self._min_interval > 0:
                elapsed = time.monotonic() - _last_request_started_at
                remaining = self._min_interval - elapsed
                if remaining > 0:
                    await asyncio.sleep(remaining)
            _last_request_started_at = time.monotonic()
        return self

    async def __aexit__(self, exc_type, exc, tb):
        self._semaphore.release()
