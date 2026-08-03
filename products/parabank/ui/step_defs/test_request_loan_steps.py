"""TS_09 Request Loan — step definitions.

New module (no prior automation existed for it); built entirely on the
new RequestLoanPage page object.
"""

from pytest_bdd import scenario, when, then

from framework.utils.sync_bridge import async_step
from products.parabank.ui.data_loader import load_config


@scenario("request_loan.feature", "Apply for a loan with valid details")
def test_apply_for_loan_with_valid_details():
    pass


@when("the user applies for a loan funded from their Checking account")
@async_step
async def apply_for_loan(request_loan_page, bdd_context):
    loan_data = load_config()["request_loan"]
    await request_loan_page.open()
    await request_loan_page.request_loan(
        amount=loan_data["amount"],
        down_payment=loan_data["down_payment"],
        from_account_id=bdd_context["checking_account_id"],
    )


@then('the "Loan Request Processed" result is shown')
@async_step
async def assert_loan_processed(request_loan_page):
    assert await request_loan_page.is_loan_processed()


@then("a loan decision of Approved or Denied is displayed")
@async_step
async def assert_loan_decision_displayed(request_loan_page):
    status_text = await request_loan_page.get_text(request_loan_page.loan_status)
    match status_text:
        case "Approved" | "Denied":
            pass
        case other:
            raise AssertionError(f"Expected a loan status of Approved or Denied, got {other!r}")
