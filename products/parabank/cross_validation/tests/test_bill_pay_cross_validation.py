import pytest


@pytest.mark.regression
async def test_bill_pay_ui_reflected_via_api(page, bill_pay_page, dashboard_page, logged_in_user, parabank_api):
    """Pays a bill through the UI, then independently confirms via the
    REST API that the paying account's transaction history reflects
    the debit — not just that the UI showed a 'Bill Payment Complete'
    confirmation.
    """
    account_numbers = await dashboard_page.get_account_numbers()
    checking_id = account_numbers[0]

    await bill_pay_page.open()
    await bill_pay_page.pay_bill(name="Cross Check Utility", amount="17", from_account_id=checking_id)
    assert await bill_pay_page.is_payment_complete(), "Expected the UI bill payment to complete"

    response = await parabank_api.get_transactions(checking_id)
    match response.status_code:
        case 200:
            transactions = response.json()
            assert any(
                t["description"] == "Bill Payment to Cross Check Utility" and t["amount"] == 17
                for t in transactions
            ), "Expected the UI bill payment to appear in the account's transaction history via the API"
        case other:
            pytest.fail(f"Expected 200 fetching transactions via API, got {other}")
