import time

import pytest

from framework.utils.helpers import random_username


@pytest.mark.smoke
@pytest.mark.sanity
@pytest.mark.regression
async def test_register_with_valid_details(page, register_page, dashboard_page):
    """TC-001: Register with all valid details (happy path).

    Expected: Account is created, 'Welcome <name>' is shown, user is
    auto-logged-in and redirected to Accounts Overview.
    """
    suffix = str(int(time.time()))

    await register_page.open()
    await register_page.register({
        "first_name": "Umair",
        "last_name": "Khan",
        "address": "123 Test Street",
        "city": "Lahore",
        "state": "Punjab",
        "zip_code": "54000",
        "phone": "03001234567",
        "ssn": suffix[-9:],
        "username": random_username(),
        "password": "Test@1234",
        "confirm_password": "Test@1234",
    })

    assert await dashboard_page.is_loaded(), (
        "Expected to land on Accounts Overview after successful registration"
    )
    assert "Welcome" in await dashboard_page.get_heading_text()


@pytest.mark.regression
async def test_register_with_blank_first_name(page, register_page):
    """TC-002: Register with blank First Name.

    Expected: Form re-displays with a required-field validation error;
    account is NOT created.
    """
    await register_page.open()
    await register_page.register({
        # first_name intentionally omitted
        "last_name": "Khan",
        "address": "123 Test Street",
        "city": "Lahore",
        "state": "Punjab",
        "zip_code": "54000",
        "phone": "03001234567",
        "ssn": "111223333",
        "username": random_username(),
        "password": "Test@1234",
        "confirm_password": "Test@1234",
    })

    # Registration should NOT succeed — we should still be on register.htm,
    # not redirected to overview.htm
    assert "register.htm" in register_page.current_url, (
        "Expected to remain on the Register page when First Name is blank"
    )
