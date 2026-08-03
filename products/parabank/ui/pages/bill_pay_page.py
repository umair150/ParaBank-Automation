from framework.reporting.reporter import log_step
from products.parabank.ui.pages.parabank_base_page import ParaBankBasePage


class BillPayPage(ParaBankBasePage):
    """Bill Payment Service page (billpay.htm).

    Fields are addressed by `name` attribute, not `id` — confirmed
    against the live markup, which gives every input a `name` (e.g.
    "payee.name") but no `id`. #fromAccountId here is server-rendered
    on load like Find Transactions' #accountId, not populated by an
    async call afterward, so no dropdown-populate race applies.

    Validation is entirely client-side and per-field: Payee
    Name/Address/City/State/Zip/Phone only require non-empty; Account #
    and Verify Account # must both parse as numbers and match; Amount
    only needs to parse as a number (no positivity/zero check exists,
    confirmed live). Submit is an AJAX POST to
    services_proxy/bank/billpay; a malicious payee name (e.g. a
    <script> tag) is rejected upstream with an HTTP 403, which then
    surfaces as the generic #billpayError banner.
    """

    def __init__(self, page):
        super().__init__(page)
        self.payee_name_input = page.locator("[name='payee.name']")
        self.address_input = page.locator("[name='payee.address.street']")
        self.city_input = page.locator("[name='payee.address.city']")
        self.state_input = page.locator("[name='payee.address.state']")
        self.zip_code_input = page.locator("[name='payee.address.zipCode']")
        self.phone_input = page.locator("[name='payee.phoneNumber']")
        self.account_number_input = page.locator("[name='payee.accountNumber']")
        self.verify_account_input = page.locator("[name='verifyAccount']")
        self.amount_input = page.locator("[name='amount']")
        self.from_account_select = page.locator("[name='fromAccountId']")
        self.send_payment_button = page.get_by_role("button", name="Send Payment")

        self.result_container = page.locator("#billpayResult")
        self.error_container = page.locator("#billpayError")

        self.name_error = page.locator("#validationModel-name")
        self.address_error = page.locator("#validationModel-address")
        self.city_error = page.locator("#validationModel-city")
        self.state_error = page.locator("#validationModel-state")
        self.zip_error = page.locator("#validationModel-zipCode")
        self.phone_error = page.locator("#validationModel-phoneNumber")
        self.account_empty_error = page.locator("#validationModel-account-empty")
        self.account_invalid_error = page.locator("#validationModel-account-invalid")
        self.verify_account_mismatch_error = page.locator("#validationModel-verifyAccount-mismatch")
        self.amount_invalid_error = page.locator("#validationModel-amount-invalid")

    async def open(self):
        await self.goto("/billpay.htm")
        return self

    async def pay_bill(
        self,
        name: str = "Electric Co",
        address: str = "1 Main St",
        city: str = "Metropolis",
        state: str = "CA",
        zip_code: str = "90210",
        phone: str = "5551234567",
        account_number: str = "12345",
        verify_account: str = "12345",
        amount: str = "50",
        from_account_id: str = None,
    ):
        log_step(f"Fill payee details (name='{name}', amount='{amount}')")
        await self.fill(self.payee_name_input, name)
        await self.fill(self.address_input, address)
        await self.fill(self.city_input, city)
        await self.fill(self.state_input, state)
        await self.fill(self.zip_code_input, zip_code)
        await self.fill(self.phone_input, phone)
        await self.fill(self.account_number_input, account_number)
        await self.fill(self.verify_account_input, verify_account)
        await self.fill(self.amount_input, amount)
        if from_account_id:
            log_step(f"Select From Account '{from_account_id}'")
            await self.from_account_select.select_option(from_account_id)
        log_step("Click Send Payment button")
        await self.click(self.send_payment_button)

    async def is_payment_complete(self, timeout: int = 5000) -> bool:
        """Waits briefly for the 'Bill Payment Complete' confirmation.
        Returns False (rather than raising) if it never appears, so
        negative test cases can assert directly without a try/except.
        """
        log_step("Verify 'Bill Payment Complete' confirmation")
        try:
            await self.result_container.wait_for(state="visible", timeout=timeout)
            return True
        except Exception:
            return False

    async def get_result_text(self) -> str:
        return await self.get_text(self.result_container)

    async def is_error_shown(self, timeout: int = 5000) -> bool:
        """Waits briefly for the generic error banner, mirroring
        is_payment_complete() — without a wait here, this races the
        billpay AJAX call and reads a false negative before the 403
        response (or any response) has come back.
        """
        try:
            await self.error_container.wait_for(state="visible", timeout=timeout)
            return True
        except Exception:
            return False
