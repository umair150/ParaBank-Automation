from framework.reporting.reporter import log_step
from products.parabank.ui.pages.parabank_base_page import ParaBankBasePage


class RegisterPage(ParaBankBasePage):
    """Registration page (register.htm).

    ParaBank's real field IDs use dotted names (e.g. 'customer.firstName'),
    which need escaping in a CSS ID selector — hence the backslashes below.
    """

    def __init__(self, page):
        super().__init__(page)
        self.first_name = page.locator("#customer\\.firstName")
        self.last_name = page.locator("#customer\\.lastName")
        self.address = page.locator("#customer\\.address\\.street")
        self.city = page.locator("#customer\\.address\\.city")
        self.state = page.locator("#customer\\.address\\.state")
        self.zip_code = page.locator("#customer\\.address\\.zipCode")
        self.phone = page.locator("#customer\\.phoneNumber")
        self.ssn = page.locator("#customer\\.ssn")
        self.username = page.locator("#customer\\.username")
        self.password = page.locator("#customer\\.password")
        self.confirm_password = page.locator("#repeatedPassword")
        self.register_button = page.locator("input[value='Register']")
        self.page_heading = page.locator("h1.title")

    async def open(self):
        await self.goto("/register.htm")
        return self

    async def register(self, data: dict):
        """data keys: first_name, last_name, address, city, state,
        zip_code, phone, ssn, username, password, confirm_password.
        Any key left out of `data` is simply left blank — useful for
        the required-field validation test cases (TC-002, TC-003, etc.)
        """
        log_step(f"Fill registration form for username '{data.get('username', '')}'")
        await self.fill(self.first_name, data.get("first_name", ""))
        await self.fill(self.last_name, data.get("last_name", ""))
        await self.fill(self.address, data.get("address", ""))
        await self.fill(self.city, data.get("city", ""))
        await self.fill(self.state, data.get("state", ""))
        await self.fill(self.zip_code, data.get("zip_code", ""))
        await self.fill(self.phone, data.get("phone", ""))
        await self.fill(self.ssn, data.get("ssn", ""))
        await self.fill(self.username, data.get("username", ""))
        await self.fill(self.password, data.get("password", ""))
        await self.fill(self.confirm_password, data.get("confirm_password", ""))
        log_step("Click Register button")
        await self.click(self.register_button)

    async def get_heading_text(self) -> str:
        """After success this reads 'Welcome <name>'; after a validation
        failure the form re-renders and this still reads 'Signing up...'"""
        return await self.get_text(self.page_heading)
