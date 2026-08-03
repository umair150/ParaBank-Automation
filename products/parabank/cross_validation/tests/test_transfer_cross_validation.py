import pytest


@pytest.mark.regression
async def test_transfer_ui_reflected_via_api(
    page, transfer_page, dashboard_page, funded_user_two_accounts, parabank_api
):
    """Transfers funds through the UI, then independently confirms via
    the REST API that both accounts' transaction histories reflect
    the same amount — the backend's ledger, not just the UI's
    'Transfer Complete!' banner, is the source of truth here.
    """
    savings_id = funded_user_two_accounts["savings_account_id"]
    account_numbers = await dashboard_page.get_account_numbers()
    checking_id = next(a for a in account_numbers if a != savings_id)

    await transfer_page.open()
    await transfer_page.transfer(amount="35", to_account_id=savings_id, from_account_id=checking_id)
    assert await transfer_page.is_transfer_complete(), "Expected the UI transfer to complete"

    checking_response = await parabank_api.get_transactions(checking_id)
    savings_response = await parabank_api.get_transactions(savings_id)

    match (checking_response.status_code, savings_response.status_code):
        case (200, 200):
            checking_txns = checking_response.json()
            savings_txns = savings_response.json()
            assert any(t["amount"] == 35 and t["type"] == "Debit" for t in checking_txns), (
                "Expected the UI transfer's $35 debit to appear in the checking account via the API"
            )
            assert any(t["amount"] == 35 and t["type"] == "Credit" for t in savings_txns), (
                "Expected the UI transfer's $35 credit to appear in the savings account via the API"
            )
        case other:
            pytest.fail(f"Expected 200/200 fetching both accounts' transactions via API, got {other}")
