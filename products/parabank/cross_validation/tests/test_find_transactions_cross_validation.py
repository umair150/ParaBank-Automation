import pytest


@pytest.mark.regression
async def test_transaction_created_via_api_is_findable_via_ui(
    page, find_transactions_page, funded_user_two_accounts, parabank_api
):
    """Creates a transaction directly through the REST API (a deposit),
    then confirms the UI's Find Transactions search surfaces it —
    proving the UI's search reads from the same backend state the API
    writes to, not a stale or different data source.
    """
    savings_id = funded_user_two_accounts["savings_account_id"]

    deposit_response = await parabank_api.deposit(savings_id, 63)
    match deposit_response.status_code:
        case 200:
            pass
        case other:
            pytest.fail(f"Expected 200 depositing via API, got {other}")

    await find_transactions_page.open()
    await find_transactions_page.select_account(savings_id)
    transactions = await find_transactions_page.get_transactions_after(
        lambda: find_transactions_page.find_by_amount("63"), account_id=savings_id
    )

    assert any(
        t["credit"] == "$63.00" for t in transactions
    ), (
        "Expected the API-created $63 deposit to be findable via the UI's Find Transactions "
        f"search, got {transactions}"
    )
