import time

from playwright.sync_api import FrameLocator, Locator, Page

from framework.reporting.reporter import log_step


class BasePage:
    """Shared behavior for all Page Objects, across any product.

    Individual page classes should focus on locators and page-specific
    workflows; generic waits/actions live here so they're consistent
    everywhere. base_url/timeout are passed in rather than imported,
    so this class carries no knowledge of any particular product.
    """

    def __init__(self, page: Page, base_url: str = "", timeout: int = 10000):
        self.page = page
        self.base_url = base_url
        self.page.set_default_timeout(timeout)

    def goto(self, path: str = ""):
        log_step(f"Navigate to {path or '/'}")
        self.page.goto(f"{self.base_url}{path}")

    def click(self, locator: Locator):
        locator.click()

    def fill(self, locator: Locator, value: str):
        locator.fill(value)

    def get_text(self, locator: Locator) -> str:
        return locator.inner_text().strip()

    def is_visible(self, locator: Locator) -> bool:
        return locator.is_visible()

    def select_option(self, locator: Locator, value: str):
        locator.select_option(value)

    def check(self, locator: Locator):
        locator.check()

    def uncheck(self, locator: Locator):
        locator.uncheck()

    def hover(self, locator: Locator):
        locator.hover()

    def upload_file(self, locator: Locator, file_path: str):
        locator.set_input_files(file_path)

    def drag_and_drop(self, source: Locator, target: Locator):
        source.drag_to(target)

    def switch_to_frame(self, selector: str) -> FrameLocator:
        return self.page.frame_locator(selector)

    def get_table_as_list(self, table_locator: Locator) -> list:
        """Reads an HTML table into a list of rows, each a list of cell
        strings — generic enough for any <table>/<tr>/<td|th> markup."""
        return [row.locator("th, td").all_inner_texts() for row in table_locator.locator("tr").all()]

    def verify_text_equals(self, locator: Locator, expected: str):
        actual = self.get_text(locator)
        assert actual == expected, f"Expected text '{expected}', got '{actual}'"

    def wait_until_visible(self, locator: Locator, timeout: float = None):
        locator.wait_for(state="visible", timeout=timeout)

    def wait_until_enabled(self, locator: Locator, timeout: int = 10000):
        """Playwright has no built-in 'enabled' wait state, so this polls
        is_enabled() directly rather than relying on wait_for()."""
        deadline = time.monotonic() + timeout / 1000
        while time.monotonic() < deadline:
            if locator.is_enabled():
                return
            time.sleep(0.1)
        raise TimeoutError(f"Locator did not become enabled within {timeout}ms")

    def wait_for_url_contains(self, fragment: str):
        self.page.wait_for_url(f"**/*{fragment}*")

    @property
    def current_url(self) -> str:
        return self.page.url
