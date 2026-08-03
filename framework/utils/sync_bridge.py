"""Bridges pytest-bdd's synchronous step-calling convention to the
async Page Objects used everywhere else in this suite.

pytest-bdd 7.x calls @given/@when/@then functions directly, not
awaited — it has no native async step support. This decorator lets a
step function be written as `async def` like every other page-object
caller, while still being something pytest-bdd can invoke
synchronously: it runs the coroutine to completion on the same
session-scoped event loop the Page objects were created on (see
framework.core.driver_factory.get_session_loop), not a fresh loop via
asyncio.run() — Playwright's async objects can't be awaited from a
loop other than the one that created them.

Usage — @async_step goes directly on the async function, with
@given/@when/@then on top of that:

    @given("the user is on the Login page")
    @async_step
    async def open_login_page(login_page):
        await login_page.open()
"""

import functools

from framework.core.driver_factory import get_session_loop


def async_step(func):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        loop = get_session_loop()
        return loop.run_until_complete(func(*args, **kwargs))
    return wrapper
