"""Small retry helper for flaky UI interactions against live demo sites."""

from playwright.async_api import TimeoutError as PlaywrightTimeoutError


async def retry_once(action):
    try:
        return await action()
    except PlaywrightTimeoutError:
        return await action()
