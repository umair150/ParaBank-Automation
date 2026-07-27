import pytest
from playwright.sync_api import sync_playwright

from framework.config.base_config import HEADLESS


@pytest.fixture(scope="session")
def playwright_instance():
    with sync_playwright() as p:
        yield p


@pytest.fixture(scope="session")
def browser(playwright_instance):
    """One browser process for the whole test session — launched once,
    not per test, so a headed run doesn't pop open a new window for
    every test case.
    """
    browser = playwright_instance.chromium.launch(headless=HEADLESS)
    yield browser
    browser.close()


@pytest.fixture(scope="session")
def context(browser):
    """One browser context for the whole session, reused by every test."""
    context = browser.new_context()
    yield context
    context.close()


@pytest.fixture(scope="session")
def page(context):
    """One page for the whole session, reused by every test."""
    page = context.new_page()
    yield page
