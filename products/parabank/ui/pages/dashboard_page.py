from framework.reporting.reporter import log_step
from products.parabank.ui.pages.parabank_base_page import ParaBankBasePage


class DashboardPage(ParaBankBasePage):
    """Accounts Overview page (overview.htm) — landing page after a
    successful login or registration."""

    def __init__(self, page):
        super().__init__(page)
        # NOTE: the heading text here is NOT consistent across flows —
        # a fresh registration shows "Welcome <name>", a normal login
        # shows "Accounts Overview" — and ParaBank's shared page
        # template also includes a hidden "Error!" banner (same
        # h1.title class) present on every page. `.first` sidesteps
        # the resulting strict-mode ambiguity for cases that just want
        # *some* heading text; is_loaded() below uses a more reliable
        # signal instead of depending on heading text at all.
        self.page_heading = page.locator("h1.title").first
        self.account_table = page.locator("#accountTable")
        self.logout_link = page.get_by_role("link", name="Log Out")
        self.accounts_overview_link = page.get_by_role("link", name="Accounts Overview")

    async def open(self):
        await self.goto("/overview.htm")
        return self

    async def is_loaded(self) -> bool:
        # The Log Out link only appears when genuinely authenticated,
        # and its text/presence doesn't change between the
        # post-registration and post-login flows — unlike the heading.
        log_step("Verify Accounts Overview loaded (Log Out link visible)")
        await self.logout_link.wait_for(state="visible")
        return await self.is_visible(self.logout_link)

    async def get_heading_text(self) -> str:
        return await self.get_text(self.page_heading)

    async def get_account_numbers(self) -> list:
        # Confirmed via a live Playwright codegen recording: a real
        # user flow explicitly (re)visits Accounts Overview after
        # registration/account-opening rather than trusting whatever
        # page the previous action's redirect happened to land on.
        # goto() waits for the 'load' event, which is a stronger
        # guarantee than the implicit wait a click-triggered
        # navigation gives us — this avoids the race that was causing
        # #accountTable's rows to sometimes not be there yet.
        await self.open()
        attempts = 3
        for attempt in range(1, attempts + 1):
            try:
                await self.account_table.locator("a").first.wait_for(state="visible", timeout=10000)
                break
            except Exception:
                if attempt == attempts:
                    raise
                # The shared public demo instance is occasionally just
                # slow, not broken — a fresh reload gives it another
                # chance before we fail the test.
                await self.open()
        log_step("Read account numbers from Accounts Overview")
        return await self.account_table.locator("a").all_inner_texts()

    async def logout(self):
        log_step("Click Log Out")
        await self.click(self.logout_link)
