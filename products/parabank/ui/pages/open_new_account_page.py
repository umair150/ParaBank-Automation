from framework.reporting.reporter import log_step
from products.parabank.ui.pages.parabank_base_page import ParaBankBasePage


class OpenNewAccountPage(ParaBankBasePage):
    """Open New Account page (openaccount.htm).

    NOTE: selectors below are confirmed against a real Playwright
    codegen recording, not guessed. Two things that weren't obvious
    up front: the account-type dropdown takes numeric VALUES ("0" =
    Checking, "1" = Savings), not label text; and the submit control
    is best targeted by role+name rather than an assumed ID.
    """

    ACCOUNT_TYPE_VALUES = {"CHECKING": "0", "SAVINGS": "1"}

    def __init__(self, page):
        super().__init__(page)
        self.account_type_select = page.locator("#type")
        self.from_account_select = page.locator("#fromAccountId")
        self.open_account_button = page.get_by_role("button", name="Open New Account")
        self.confirmation_heading = page.get_by_role("heading", name="Account Opened!")
        self.new_account_link = page.locator("#newAccountId")

    async def open(self):
        await self.goto("/openaccount.htm")
        return self

    async def select_account_type(self, account_type: str = "SAVINGS"):
        """Selects the account type without submitting — for cases that
        test navigating away mid-flow (e.g. TC-049)."""
        await self.account_type_select.select_option(self.ACCOUNT_TYPE_VALUES[account_type.upper()])

    async def wait_for_from_account_options(self, account_type: str = None):
        """The page populates #fromAccountId via an async getAccounts() AJAX
        call on load. Clicking submit before that resolves throws inside
        the page's own handler (accounts.selectedOption is still null),
        so the createAccount request never fires and the confirmation
        heading never appears — this is what caused headless timeouts.

        One retry-via-reload: the shared public ParaBank demo instance's
        AJAX call occasionally doesn't resolve within the default timeout
        (same documented flakiness as DashboardPage.get_account_numbers())
        — a fresh page load gives it a second chance before we fail.
        `account_type` re-applies the type selection lost by that reload;
        omit it only if the caller hasn't selected one yet.
        """
        try:
            await self.from_account_select.locator("option").first.wait_for(state="attached")
        except Exception:
            await self.open()
            if account_type:
                await self.account_type_select.select_option(self.ACCOUNT_TYPE_VALUES[account_type.upper()])
            await self.from_account_select.locator("option").first.wait_for(state="attached")

    async def open_new_account(self, account_type: str = "SAVINGS", from_account_id: str = None) -> str:
        """account_type: 'CHECKING' or 'SAVINGS'.
        from_account_id is optional — ParaBank auto-selects your only/
        first existing account as the funding source by default, so
        this only needs to be passed if you have multiple accounts
        and want a specific one.
        Returns the new account number.
        """
        log_step(f"Select account type '{account_type}'")
        await self.account_type_select.select_option(self.ACCOUNT_TYPE_VALUES[account_type.upper()])
        await self.wait_for_from_account_options(account_type)
        if from_account_id:
            log_step(f"Select From Account '{from_account_id}'")
            await self.from_account_select.select_option(from_account_id)
        log_step("Click Open New Account button")
        await self.click(self.open_account_button)
        log_step("Verify 'Account Opened!' confirmation")
        await self.confirmation_heading.wait_for(state="visible")
        return await self.get_text(self.new_account_link)
