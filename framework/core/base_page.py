import asyncio
import time

from playwright.async_api import FrameLocator, Locator, Page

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
        # set_default_timeout is a synchronous call even on an async
        # Page — it just records a value used by future waits, no I/O.
        self.page.set_default_timeout(timeout)

    async def goto(self, path: str = ""):
        log_step(f"Navigate to {path or '/'}")
        await self.page.goto(f"{self.base_url}{path}")

    async def click(self, locator: Locator):
        await locator.click()

    async def fill(self, locator: Locator, value: str):
        await locator.fill(value)

    async def get_text(self, locator: Locator) -> str:
        text = await locator.inner_text()
        return text.strip()

    async def is_visible(self, locator: Locator) -> bool:
        return await locator.is_visible()

    async def select_option(self, locator: Locator, value: str):
        await locator.select_option(value)

    async def check(self, locator: Locator):
        await locator.check()

    async def uncheck(self, locator: Locator):
        await locator.uncheck()

    async def hover(self, locator: Locator):
        await locator.hover()

    async def upload_file(self, locator: Locator, file_path: str):
        await locator.set_input_files(file_path)

    async def drag_and_drop(self, source: Locator, target: Locator):
        await source.drag_to(target)

    def switch_to_frame(self, selector: str) -> FrameLocator:
        return self.page.frame_locator(selector)

    async def get_table_as_list(self, table_locator: Locator) -> list:
        """Reads an HTML table into a list of rows, each a list of cell
        strings — generic enough for any <table>/<tr>/<td|th> markup."""
        rows = await table_locator.locator("tr").all()
        table = []
        for row in rows:
            table.append(await row.locator("th, td").all_inner_texts())
        return table

    async def verify_text_equals(self, locator: Locator, expected: str):
        actual = await self.get_text(locator)
        assert actual == expected, f"Expected text '{expected}', got '{actual}'"

    async def wait_until_visible(self, locator: Locator, timeout: float = None):
        await locator.wait_for(state="visible", timeout=timeout)

    async def wait_until_enabled(self, locator: Locator, timeout: int = 10000):
        """Playwright has no built-in 'enabled' wait state, so this polls
        is_enabled() directly rather than relying on wait_for()."""
        deadline = time.monotonic() + timeout / 1000
        while time.monotonic() < deadline:
            if await locator.is_enabled():
                return
            await asyncio.sleep(0.1)
        raise TimeoutError(f"Locator did not become enabled within {timeout}ms")

    async def wait_for_url_contains(self, fragment: str):
        await self.page.wait_for_url(f"**/*{fragment}*")

    @property
    def current_url(self) -> str:
        return self.page.url
