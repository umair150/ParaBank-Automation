import asyncio

import pytest_asyncio
from playwright.async_api import async_playwright

from framework.config.base_config import HEADLESS

_session_loop = None


def get_session_loop():
    """The event loop the session-scoped browser/context/page fixtures
    run on. Sync pytest hooks (e.g. screenshot-on-failure in
    framework.reporting.html_report) run outside any coroutine and
    can't just asyncio.run() a fresh loop to call back into the async
    Page — Playwright's async objects are bound to the loop that
    created them. They fetch that loop here instead and drive the one
    coroutine they need via loop.run_until_complete(), which is safe
    since this loop is always idle (not running) by the time a
    'call'-phase hook fires. Returns None if no UI fixture has been
    used yet this session (e.g. an API-only run).
    """
    return _session_loop


@pytest_asyncio.fixture(scope="session", loop_scope="session")
async def playwright_instance():
    global _session_loop
    _session_loop = asyncio.get_running_loop()
    async with async_playwright() as p:
        yield p


@pytest_asyncio.fixture(scope="session", loop_scope="session")
async def browser(playwright_instance):
    """One browser process for the whole test session — launched once,
    not per test, so a headed run doesn't pop open a new window for
    every test case.
    """
    browser = await playwright_instance.chromium.launch(headless=HEADLESS)
    yield browser
    await browser.close()


@pytest_asyncio.fixture(scope="session", loop_scope="session")
async def context(browser):
    """One browser context for the whole session, reused by every test."""
    context = await browser.new_context()
    yield context
    await context.close()


@pytest_asyncio.fixture(scope="session", loop_scope="session")
async def page(context):
    """One page for the whole session, reused by every test."""
    page = await context.new_page()
    yield page
