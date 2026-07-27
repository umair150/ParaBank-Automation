"""Small retry helper for flaky UI interactions against live demo sites."""

from playwright.sync_api import TimeoutError as PlaywrightTimeoutError


def retry_once(action):
    try:
        return action()
    except PlaywrightTimeoutError:
        return action()
