from framework.reporting.reporter import log_step
from products.parabank.ui.pages.parabank_base_page import ParaBankBasePage


class ForgotLoginPage(ParaBankBasePage):
    """Customer Lookup / Forgot Login Info page (lookup.htm).

    Selectors confirmed against the live rendered markup. A successful
    lookup re-renders the same page (h1.title stays 'Customer Lookup')
    but with a distinct confirmation paragraph and auto-logs the user
    in — confirmed live via a real registration + lookup round trip. A
    non-matching lookup instead renders the shared generic error
    layout (h1.title 'Error!', p.error), same pattern as LoginPage's
    error_message.
    """

    def __init__(self, page):
        super().__init__(page)
        self.first_name = page.locator("#firstName")
        self.last_name = page.locator("#lastName")
        self.address = page.locator("#address\\.street")
        self.city = page.locator("#address\\.city")
        self.state = page.locator("#address\\.state")
        self.zip_code = page.locator("#address\\.zipCode")
        self.ssn = page.locator("#ssn")
        self.find_button = page.get_by_role("button", name="Find My Login Info")

        self.success_message = page.get_by_text(
            "Your login information was located successfully."
        )
        self.error_message = page.locator("p.error")

    async def open(self):
        await self.goto("/lookup.htm")
        return self

    async def find_login_info(self, data: dict):
        """data keys: first_name, last_name, address, city, state,
        zip_code, ssn."""
        log_step(f"Fill Forgot Login Info form for SSN '{data.get('ssn', '')}'")
        await self.fill(self.first_name, data.get("first_name", ""))
        await self.fill(self.last_name, data.get("last_name", ""))
        await self.fill(self.address, data.get("address", ""))
        await self.fill(self.city, data.get("city", ""))
        await self.fill(self.state, data.get("state", ""))
        await self.fill(self.zip_code, data.get("zip_code", ""))
        await self.fill(self.ssn, data.get("ssn", ""))
        log_step("Click Find My Login Info button")
        await self.click(self.find_button)

    async def is_lookup_successful(self, timeout: int = 5000) -> bool:
        log_step("Verify login info was located successfully")
        try:
            await self.success_message.wait_for(state="visible", timeout=timeout)
            return True
        except Exception:
            return False

    async def get_error_message(self) -> str:
        return await self.get_text(self.error_message)
