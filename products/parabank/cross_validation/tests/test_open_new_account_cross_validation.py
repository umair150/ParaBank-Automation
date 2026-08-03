import re

import pytest


@pytest.mark.regression
async def test_open_new_account_ui_matches_backend_record(
    page, open_new_account_page, logged_in_user, parabank_api
):
    """Opens a new Savings account through the UI, then independently
    confirms via the REST API that the account really exists, has the
    right type, and was funded with the $100 minimum balance ParaBank
    debits on account creation — not just that the UI showed an
    'Account Opened!' confirmation.
    """
    await open_new_account_page.open()
    new_account_number = await open_new_account_page.open_new_account(account_type="SAVINGS")
    assert re.fullmatch(r"\d+", new_account_number), (
        f"Expected a numeric new account number, got {new_account_number!r}"
    )

    response = await parabank_api.get_account(new_account_number)
    match response.status_code:
        case 200:
            account = response.json()
            assert account["type"] == "SAVINGS"
            assert account["balance"] == 100.00
            assert account["customerId"] > 0
        case other:
            pytest.fail(f"Expected 200 fetching the newly UI-opened account via API, got {other}")
