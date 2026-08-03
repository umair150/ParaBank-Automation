import pytest


@pytest.mark.regression
async def test_login_ui_and_api_agree_on_identity(page, login_page, dashboard_page, registered_user, parabank_api):
    """Logs in through the UI with the same credentials the REST login
    endpoint accepts, and confirms both surfaces authenticate to the
    SAME underlying customer — not just that both happen to return
    success independently.
    """
    api_response = await parabank_api.login(registered_user["username"], registered_user["password"])
    match api_response.status_code:
        case 200:
            api_customer = api_response.json()
        case other:
            pytest.fail(f"Expected 200 from API login with valid credentials, got {other}")

    await login_page.open()
    await login_page.login(registered_user["username"], registered_user["password"])
    assert await dashboard_page.is_loaded(), "Expected UI login to succeed with the same credentials the API accepted"

    ui_account_numbers = set(await dashboard_page.get_account_numbers())

    accounts_response = await parabank_api.get_customer_accounts(api_customer["id"])
    match accounts_response.status_code:
        case 200:
            api_account_ids = {str(a["id"]) for a in accounts_response.json()}
        case other:
            pytest.fail(f"Expected 200 fetching accounts for the logged-in customer, got {other}")

    assert ui_account_numbers == api_account_ids, (
        f"Expected the UI's displayed accounts {ui_account_numbers} to match the API's "
        f"accounts for the same customer {api_account_ids} — both surfaces should be reading "
        f"the same backend identity"
    )
