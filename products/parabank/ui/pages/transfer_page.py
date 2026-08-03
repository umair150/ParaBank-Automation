from framework.reporting.reporter import log_step
from products.parabank.ui.pages.parabank_base_page import ParaBankBasePage


class TransferPage(ParaBankBasePage):
    """Transfer Funds page (transfer.htm).

    NOTE: selectors confirmed against a real Playwright codegen
    recording. The submit control is targeted by role+name, not an
    assumed #transferButton ID. from_account_id is optional in
    transfer() below because ParaBank auto-selects your existing
    account as the default funding source (confirmed by the same
    recording, which never had to touch #fromAccountId at all).
    """

    def __init__(self, page):
        super().__init__(page)
        self.amount_input = page.locator("#amount")
        self.from_account_select = page.locator("#fromAccountId")
        self.to_account_select = page.locator("#toAccountId")
        self.transfer_button = page.get_by_role("button", name="Transfer")
        self.confirmation_heading = page.get_by_role("heading", name="Transfer Complete!")

    async def open(self):
        await self.goto("/transfer.htm")
        return self

    async def transfer(self, amount: str, to_account_id: str, from_account_id: str = None):
        log_step(f"Enter transfer amount '{amount}'")
        await self.fill(self.amount_input, amount)
        if from_account_id:
            # Same async-populated-dropdown race as OpenNewAccountPage's
            # #fromAccountId: this select starts empty and is filled by a
            # getAccounts() AJAX call. No prior test explicitly selected a
            # from-account here (they all relied on the default), so this
            # never surfaced until a test needed a specific funding account.
            log_step(f"Select From Account '{from_account_id}'")
            await self.from_account_select.locator("option").first.wait_for(state="attached")
            await self.from_account_select.select_option(from_account_id)
        log_step(f"Select To Account '{to_account_id}'")
        await self.to_account_select.select_option(to_account_id)
        log_step("Click Transfer button")
        await self.click(self.transfer_button)

    async def is_transfer_complete(self, timeout: int = 5000) -> bool:
        """Waits briefly for the 'Transfer Complete!' confirmation.
        Returns False (rather than raising) if it never appears, so
        negative test cases can assert directly without a try/except.
        """
        log_step("Verify 'Transfer Complete!' confirmation")
        try:
            await self.confirmation_heading.wait_for(state="visible", timeout=timeout)
            return True
        except Exception:
            return False
