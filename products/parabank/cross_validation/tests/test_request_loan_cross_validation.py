import pytest


@pytest.mark.regression
async def test_request_loan_ui_and_api_both_reachable_for_same_customer(
    page, request_loan_page, dashboard_page, logged_in_user, parabank_api
):
    """Best-effort cross-check only: ParaBank's public demo loan
    endpoint is documented (see ParaBankApi.request_loan) as
    unreliable, frequently 500ing because its backend loan-provider
    dependency is broken on the shared instance. This doesn't assert
    the UI and API produce identical loan decisions — the flaky
    backend can't guarantee that — only that both surfaces are
    independently reachable for the same customer, and that the UI
    path reaches a terminal Approved/Denied decision.
    """
    account_numbers = await dashboard_page.get_account_numbers()
    checking_id = account_numbers[0]
    customer_id = (await parabank_api.get_account(checking_id)).json()["customerId"]

    api_response = await parabank_api.request_loan(customer_id, 500, 400, checking_id)
    match api_response.status_code:
        case 200 | 500:
            pass
        case other:
            pytest.fail(f"Unexpected status from API requestLoan for this customer: {other}")

    await request_loan_page.open()
    await request_loan_page.request_loan(amount="500", down_payment="400", from_account_id=checking_id)
    assert await request_loan_page.is_loan_processed(), (
        "Expected the UI loan request to reach a terminal Approved/Denied decision "
        "for the same customer the API path targeted"
    )
