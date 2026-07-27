"""Small retry helper for the BDD step definitions.

The shared public ParaBank demo instance is already documented
throughout this codebase as occasionally slow/flaky under load (e.g.
FindTransactionsPage.get_transactions_after()'s built-in retry for
read-after-write lag). This gives step definitions the same
"one retry and move on" resilience for actions that aren't already
covered by an existing Page Object's own retry logic.
"""

from playwright.sync_api import TimeoutError as PlaywrightTimeoutError


def retry_once(action):
    try:
        return action()
    except PlaywrightTimeoutError:
        return action()
