from framework.reporting.reporter import log_step
from products.parabank.ui.pages.parabank_base_page import ParaBankBasePage


class UpdateContactPage(ParaBankBasePage):
    """Update Profile page (updateprofile.htm).

    Selectors confirmed against the live rendered markup (curl, using an
    authenticated session). Same dotted-id escaping requirement as
    RegisterPage. The submit control is `type="button"`, not
    `type="submit"` — the page's own JS validates required fields
    client-side, then fires an AJAX POST; #updateProfileResult /
    #updateProfileError start hidden and exactly one is shown once that
    call settles, same start-hidden/exactly-one-shown pattern as
    BillPayPage's result/error containers.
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
        self.update_button = page.get_by_role("button", name="Update Profile")

        self.result_container = page.locator("#updateProfileResult")
        self.error_container = page.locator("#updateProfileError")

        self.first_name_error = page.locator("#firstName-error")
        self.last_name_error = page.locator("#lastName-error")
        self.street_error = page.locator("#street-error")
        self.city_error = page.locator("#city-error")
        self.state_error = page.locator("#state-error")
        self.zip_error = page.locator("#zipCode-error")

    async def open(self):
        await self.goto("/updateprofile.htm")
        return self

    async def update_profile(self, data: dict):
        """data keys: first_name, last_name, address, city, state,
        zip_code, phone. Any key left out of `data` clears that field
        (the page pre-fills all fields from the current customer record
        on load, so an explicit blank is needed to actually test the
        required-field validation).

        The page's own submit() JS reads the SSN from a `customer`
        object populated by an async getCustomer() call fired on load
        — clicking Update Profile before that call resolves finds
        `customer` still null and throws inside the click handler,
        silently swallowing the submit (no result, no error, nothing).
        Waiting for the phone field (never intentionally blanked by any
        scenario here) to be pre-filled confirms getCustomer() finished.
        """
        log_step("Wait for the current profile data to load")
        await self.page.wait_for_function(
            "document.querySelector('#customer\\\\.phoneNumber').value !== ''"
        )
        log_step(f"Fill Update Profile form (city='{data.get('city', '')}')")
        for locator, key in (
            (self.first_name, "first_name"),
            (self.last_name, "last_name"),
            (self.address, "address"),
            (self.city, "city"),
            (self.state, "state"),
            (self.zip_code, "zip_code"),
            (self.phone, "phone"),
        ):
            if key in data:
                await self.fill(locator, data[key])
        log_step("Click Update Profile button")
        await self.click(self.update_button)

    async def is_update_complete(self, timeout: int = 10000) -> bool:
        """Waits briefly for the 'Profile Updated' confirmation.
        Returns False (rather than raising) if it never appears, so
        negative test cases can assert directly without a try/except —
        mirrors TransferPage.is_transfer_complete()."""
        log_step("Verify 'Profile Updated' confirmation")
        try:
            await self.result_container.wait_for(state="visible", timeout=timeout)
            return True
        except Exception:
            return False
