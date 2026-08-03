from framework.reporting.reporter import log_step
from products.parabank.ui.pages.parabank_base_page import ParaBankBasePage


class LoginPage(ParaBankBasePage):
    """Home page (index.htm) — contains the username/password login form."""

    def __init__(self, page):
        super().__init__(page)
        self.username_input = page.locator("input[name='username']")
        self.password_input = page.locator("input[name='password']")
        self.login_button = page.locator("input.button[type='submit']")
        self.error_message = page.locator("p.error")

    async def open(self):
        await self.goto("/index.htm")
        return self

    async def login(self, username: str, password: str):
        log_step(f"Enter username '{username}' and password")
        await self.fill(self.username_input, username)
        await self.fill(self.password_input, password)
        log_step("Click Login button")
        await self.click(self.login_button)

    async def get_error_message(self) -> str:
        return await self.get_text(self.error_message)
