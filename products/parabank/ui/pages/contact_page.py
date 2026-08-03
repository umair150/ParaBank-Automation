from framework.reporting.reporter import log_step
from products.parabank.ui.pages.parabank_base_page import ParaBankBasePage


class ContactPage(ParaBankBasePage):
    """Customer Care / Contact Us page (contact.htm).

    Selectors confirmed against the live rendered markup. This is a
    plain server-rendered form submit (no AJAX, unlike Bill
    Pay/Transfer/Loan) — the confirmation is a simple 'Thank you
    <name>' paragraph on the re-rendered page, with no dedicated id.
    """

    def __init__(self, page):
        super().__init__(page)
        self.name_input = page.locator("#name")
        self.email_input = page.locator("#email")
        self.phone_input = page.locator("#phone")
        self.message_input = page.locator("#message")
        self.send_button = page.get_by_role("button", name="Send to Customer Care")

    async def open(self):
        await self.goto("/contact.htm")
        return self

    async def send_message(self, data: dict):
        """data keys: name, email, phone, message."""
        log_step(f"Fill Customer Care form (name='{data.get('name', '')}')")
        await self.fill(self.name_input, data.get("name", ""))
        await self.fill(self.email_input, data.get("email", ""))
        await self.fill(self.phone_input, data.get("phone", ""))
        await self.fill(self.message_input, data.get("message", ""))
        log_step("Click Send to Customer Care button")
        await self.click(self.send_button)

    async def is_message_sent(self, name: str, timeout: int = 5000) -> bool:
        log_step(f"Verify 'Thank you {name}' confirmation")
        try:
            await self.page.get_by_text(f"Thank you {name}").wait_for(
                state="visible", timeout=timeout
            )
            return True
        except Exception:
            return False
