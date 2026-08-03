import time

import pytest

from framework.utils.helpers import random_username


@pytest.mark.regression
async def test_registration_ui_matches_backend_record(page, register_page, dashboard_page, parabank_api):
    """Registers a customer through the UI form and independently
    re-fetches that same customer through the REST API — proving the
    UI's registration path and the backend's stored record agree on
    the submitted profile data, not just that the UI *displayed* a
    success message.
    """
    suffix = str(int(time.time() * 1000))[-9:]
    profile = {
        "first_name": "Cross",
        "last_name": "Validate",
        "address": "789 Cross St",
        "city": "Auditville",
        "state": "TX",
        "zip_code": "73301",
        "phone": "5125550000",
        "ssn": suffix,
        "username": random_username(),
        "password": "Test@1234",
        "confirm_password": "Test@1234",
    }

    await register_page.open()
    await register_page.register(profile)
    assert await dashboard_page.is_loaded(), "Expected UI registration to succeed and land on Accounts Overview"

    account_numbers = await dashboard_page.get_account_numbers()
    checking_account_id = account_numbers[0]

    account_response = await parabank_api.get_account(checking_account_id)
    match account_response.status_code:
        case 200:
            account = account_response.json()
            assert account["type"] == "CHECKING"
        case other:
            pytest.fail(
                f"Expected 200 fetching the newly UI-registered customer's account via API, got {other}"
            )

    customer_response = await parabank_api.get_customer(account["customerId"])
    match customer_response.status_code:
        case 200:
            customer = customer_response.json()
            assert customer["firstName"] == profile["first_name"]
            assert customer["lastName"] == profile["last_name"]
            assert customer["address"]["street"] == profile["address"]
            assert customer["address"]["city"] == profile["city"]
            assert customer["address"]["state"] == profile["state"]
            assert customer["address"]["zipCode"] == profile["zip_code"]
            assert customer["phoneNumber"] == profile["phone"]
        case other:
            pytest.fail(f"Expected 200 fetching the newly UI-registered customer via API, got {other}")
