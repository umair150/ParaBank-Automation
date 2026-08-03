"""TS_06 Bill Pay — step definitions.

Calls BillPayPage/FindTransactionsPage methods only. Explicitly passes
from_account_id (the shared Checking account) for the same reason as
Fund Transfer — the user has multiple accounts by this point.
"""

import pytest
from pytest_bdd import scenario, when, then, parsers

from framework.utils.sync_bridge import async_step
from products.parabank.ui.data_loader import load_config


@scenario("bill_pay.feature", "Pay a bill with all valid payee details")
def test_bill_pay_with_valid_details():
    pass


@scenario("bill_pay.feature", "Bill Pay with a blank Payee Name")
def test_bill_pay_with_blank_payee_name():
    pass


@scenario("bill_pay.feature", "Bill Pay with mismatched Account Number and Confirm Account Number")
def test_bill_pay_with_mismatched_account_numbers():
    pass


@pytest.mark.xfail(
    reason="BUG: TC-061/TC-062 -- Bill Pay accepts an amount exceeding the "
    "available balance, a negative amount, or a zero amount instead of "
    "rejecting it. Same root-cause pattern as the Transfer Funds bugs -- "
    "balance/amount validation is missing consistently across "
    "money-movement features. Logged in test case workbook, Bill Pay "
    "module, TC-061/TC-062 (Bug ID BUG-005).",
    strict=True,
)
@scenario("bill_pay.feature", "Bill Pay incorrectly accepts an invalid amount")
def test_bill_pay_with_invalid_amount():
    pass


@scenario("bill_pay.feature", "Bill Pay with a non-numeric Account Number")
def test_bill_pay_with_non_numeric_account_number():
    pass


@scenario("bill_pay.feature", "Bill Pay with non-numeric Zip Code and Phone Number")
def test_bill_pay_with_non_numeric_zip_and_phone():
    pass


@scenario("bill_pay.feature", "Bill Pay with special characters/XSS in Payee Name")
def test_bill_pay_with_xss_in_payee_name():
    pass


@scenario("bill_pay.feature", "A completed bill payment is reflected in account activity")
def test_bill_payment_reflected_in_account_activity():
    pass


@when(parsers.parse('the user pays a bill to "{name}" for "{amount}" from their Checking account'))
@async_step
async def pay_bill(bill_pay_page, bdd_context, name, amount):
    await bill_pay_page.open()
    await bill_pay_page.pay_bill(name=name, amount=amount, from_account_id=bdd_context["checking_account_id"])


@when("the user attempts to pay a bill with a blank Payee Name")
@async_step
async def pay_bill_blank_name(bill_pay_page, bdd_context):
    await bill_pay_page.open()
    await bill_pay_page.pay_bill(name="", from_account_id=bdd_context["checking_account_id"])


@when("the user attempts to pay a bill with mismatched Account Number and Confirm Account Number")
@async_step
async def pay_bill_mismatched_accounts(bill_pay_page, bdd_context):
    config = load_config()["bill_pay"]["mismatched_accounts"]
    await bill_pay_page.open()
    await bill_pay_page.pay_bill(
        account_number=config["account_number"],
        verify_account=config["verify_account"],
        from_account_id=bdd_context["checking_account_id"],
    )


@when("the user attempts to pay a bill with a non-numeric Account Number")
@async_step
async def pay_bill_non_numeric_account(bill_pay_page, bdd_context):
    config = load_config()["bill_pay"]["non_numeric_account"]
    await bill_pay_page.open()
    await bill_pay_page.pay_bill(
        account_number=config["account_number"],
        verify_account=config["verify_account"],
        from_account_id=bdd_context["checking_account_id"],
    )


@when("the user pays a bill with a non-numeric Zip Code and Phone Number")
@async_step
async def pay_bill_non_numeric_zip_phone(bill_pay_page, bdd_context):
    config = load_config()["bill_pay"]["non_numeric_zip_phone"]
    await bill_pay_page.open()
    await bill_pay_page.pay_bill(
        zip_code=config["zip_code"],
        phone=config["phone"],
        from_account_id=bdd_context["checking_account_id"],
    )


@when("the user attempts to pay a bill with an XSS payload in the Payee Name")
@async_step
async def pay_bill_xss(bill_pay_page, bdd_context):
    config = load_config()["bill_pay"]["xss_payee"]
    await bill_pay_page.open()
    await bill_pay_page.pay_bill(name=config["name"], from_account_id=bdd_context["checking_account_id"])


@when(
    parsers.parse('the user searches Find Transactions on their Checking account for amount "{amount}"'),
    target_fixture="found_transactions",
)
@async_step
async def search_transactions_by_amount(find_transactions_page, bdd_context, amount):
    # Searching immediately after a payment can hit the read-after-write
    # phantom-'undefined'-row quirk FindTransactionsPage.
    # get_transactions_after() already documents and retries for — but
    # that built-in retry re-runs the search WITHOUT re-navigating,
    # while findtrans.htm's own JS hides the search form as soon as ANY
    # search resolves, so the retry ends up filling an invisible field.
    # Re-opening the page fresh before each attempt (still only calling
    # FindTransactionsPage's own existing public methods) works around
    # that without touching the page object itself.
    transactions = []
    for _ in range(4):
        await find_transactions_page.open()
        await find_transactions_page.amount_input.wait_for(state="visible", timeout=15000)
        await find_transactions_page.select_account(bdd_context["checking_account_id"])
        await find_transactions_page.find_by_amount(amount)
        await find_transactions_page.wait_for_response()
        transactions = await find_transactions_page.get_transactions()
        if not any(t["id"] == "undefined" for t in transactions):
            return transactions
    return transactions


@then("the bill payment completes successfully")
@async_step
async def assert_bill_payment_complete(bill_pay_page):
    assert await bill_pay_page.is_payment_complete(), (
        "Expected a 'Bill Payment Complete' confirmation for a valid payment"
    )


@then("the payment confirmation shows the payee and amount")
@async_step
async def assert_payment_confirmation_details(bill_pay_page):
    config = load_config()["bill_pay"]["valid"]
    result_text = await bill_pay_page.get_result_text()
    assert config["name"] in result_text
    assert f"${float(config['amount']):.2f}" in result_text


@then('a "Payee name is required." validation error is shown')
@async_step
async def assert_payee_name_required_error(bill_pay_page):
    assert await bill_pay_page.is_visible(bill_pay_page.name_error)


@then("an account-number-mismatch validation error is shown")
@async_step
async def assert_account_mismatch_error(bill_pay_page):
    assert await bill_pay_page.is_visible(bill_pay_page.verify_account_mismatch_error)


@then("an account-number-invalid validation error is shown")
@async_step
async def assert_account_invalid_error(bill_pay_page):
    assert await bill_pay_page.is_visible(bill_pay_page.account_invalid_error)


@then("the bill payment does not complete")
@async_step
async def assert_bill_payment_not_complete(bill_pay_page):
    assert not await bill_pay_page.is_payment_complete(timeout=2000)


@then("the bill payment should be rejected")
@async_step
async def assert_bill_payment_rejected(bill_pay_page):
    assert not await bill_pay_page.is_payment_complete(), (
        "A payment with an invalid amount should be rejected, not completed"
    )


@then("the payload is blocked with a generic error banner")
@async_step
async def assert_error_banner_shown(bill_pay_page):
    assert await bill_pay_page.is_error_shown(), (
        "Expected the payload to be blocked (generic error banner), not processed"
    )


@then(parsers.parse('the account activity shows a "{description}" debit of "{debit}"'))
@async_step
async def assert_activity_reflects_payment(found_transactions, description, debit):
    assert any(
        t["description"] == description and t["debit"] == debit
        for t in found_transactions
    ), f"Expected the {debit} payment debit to appear in account activity"
