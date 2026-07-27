from playwright.sync_api import Page, Locator

from config.config import BASE_URL, TIMEOUT
from utils.reporter import log_step


class BasePage:
    """Shared behavior for all Page Objects.

    Individual page classes should focus on locators and page-specific
    workflows; generic waits/actions live here so they're consistent
    everywhere.
    """

    def __init__(self, page: Page):
        self.page = page
        self.page.set_default_timeout(TIMEOUT)

    def goto(self, path: str = ""):
        log_step(f"Navigate to {path or '/'}")
        self.page.goto(f"{BASE_URL}{path}")

    def click(self, locator: Locator):
        locator.click()

    def fill(self, locator: Locator, value: str):
        locator.fill(value)

    def get_text(self, locator: Locator) -> str:
        return locator.inner_text().strip()

    def is_visible(self, locator: Locator) -> bool:
        return locator.is_visible()

    def wait_for_url_contains(self, fragment: str):
        self.page.wait_for_url(f"**/*{fragment}*")

    @property
    def current_url(self) -> str:
        return self.page.url