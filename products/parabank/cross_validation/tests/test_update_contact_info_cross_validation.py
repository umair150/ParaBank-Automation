import pytest


@pytest.mark.regression
async def test_update_contact_info_ui_matches_backend_record(
    page, update_contact_page, dashboard_page, logged_in_user, parabank_api
):
    """Updates the profile through the UI, then independently confirms
    via the REST API that the backend's stored customer record has
    the same new values — not just that the UI showed 'Profile
    Updated'.
    """
    account_numbers = await dashboard_page.get_account_numbers()
    checking_id = account_numbers[0]
    customer_id = (await parabank_api.get_account(checking_id)).json()["customerId"]

    new_details = {
        "first_name": "Cross",
        "last_name": "Checked",
        "address": "42 Backend Ave",
        "city": "Syncville",
        "state": "WA",
        "zip_code": "98101",
        "phone": "2065550000",
    }

    await update_contact_page.open()
    await update_contact_page.update_profile(new_details)
    assert await update_contact_page.is_update_complete(), "Expected the UI profile update to complete"

    response = await parabank_api.get_customer(customer_id)
    match response.status_code:
        case 200:
            customer = response.json()
            assert customer["firstName"] == new_details["first_name"]
            assert customer["lastName"] == new_details["last_name"]
            assert customer["address"]["street"] == new_details["address"]
            assert customer["address"]["city"] == new_details["city"]
            assert customer["address"]["state"] == new_details["state"]
            assert customer["address"]["zipCode"] == new_details["zip_code"]
            assert customer["phoneNumber"] == new_details["phone"]
        case other:
            pytest.fail(f"Expected 200 fetching the UI-updated customer via API, got {other}")


@pytest.mark.regression
async def test_update_contact_info_api_reflected_in_ui(
    page, update_contact_page, dashboard_page, logged_in_user, parabank_api
):
    """The reverse direction: updates the profile through the REST API,
    then confirms the Update Profile page — on a fresh load — displays
    those same new values, proving the UI reads live backend state
    rather than anything cached client-side.
    """
    account_numbers = await dashboard_page.get_account_numbers()
    checking_id = account_numbers[0]
    customer_id = (await parabank_api.get_account(checking_id)).json()["customerId"]
    current = (await parabank_api.get_customer(customer_id)).json()

    new_details = {
        "first_name": current["firstName"],
        "last_name": current["lastName"],
        "address": "99 API Origin Rd",
        "city": "Reverseton",
        "state": "OR",
        "zip_code": "97201",
        "phone": "5035550000",
        "ssn": current["ssn"],
        "username": logged_in_user["username"],
        "password": logged_in_user["password"],
    }
    update_response = await parabank_api.update_customer(customer_id, new_details)
    match update_response.status_code:
        case 200:
            pass
        case other:
            pytest.fail(f"Expected 200 updating the customer via API, got {other}")

    await update_contact_page.open()
    # updateprofile.htm prefills every field via an async getCustomer()
    # AJAX call on load — same wait UpdateContactPage.update_profile()
    # itself uses before touching any field, needed here too since this
    # test only reads the prefilled values rather than submitting.
    await update_contact_page.page.wait_for_function(
        "document.querySelector('#customer\\\\.phoneNumber').value !== ''"
    )

    assert await update_contact_page.address.input_value() == new_details["address"]
    assert await update_contact_page.city.input_value() == new_details["city"]
    assert await update_contact_page.state.input_value() == new_details["state"]
    assert await update_contact_page.zip_code.input_value() == new_details["zip_code"]
    assert await update_contact_page.phone.input_value() == new_details["phone"]
