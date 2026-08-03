import pytest


@pytest.mark.smoke
@pytest.mark.sanity
@pytest.mark.regression
async def test_bill_pay_with_valid_details(page, bill_pay_page, logged_in_user):
    """TC-058: Pay a bill with all valid payee details (happy path)."""
    await bill_pay_page.open()
    await bill_pay_page.pay_bill(name="Electric Co", amount="50")

    assert await bill_pay_page.is_payment_complete(), (
        "Expected a 'Bill Payment Complete' confirmation for a valid payment"
    )
    result_text = await bill_pay_page.get_result_text()
    assert "Electric Co" in result_text
    assert "$50.00" in result_text


@pytest.mark.regression
async def test_bill_pay_with_blank_payee_name(page, bill_pay_page, logged_in_user):
    """TC-059: Bill Pay with blank Payee Name.

    Expected: rejected client-side ('Payee name is required.') before
    any request is sent — no server round trip, form stays visible.
    """
    await bill_pay_page.open()
    await bill_pay_page.pay_bill(name="")

    assert await bill_pay_page.is_visible(bill_pay_page.name_error)
    assert not await bill_pay_page.is_payment_complete(timeout=2000)


@pytest.mark.regression
async def test_bill_pay_with_mismatched_account_numbers(page, bill_pay_page, logged_in_user):
    """TC-060: Bill Pay with mismatched Account # and Confirm Account #.

    Expected: rejected client-side ('account numbers do not match')
    before any request is sent.
    """
    await bill_pay_page.open()
    await bill_pay_page.pay_bill(account_number="12345", verify_account="54321")

    assert await bill_pay_page.is_visible(bill_pay_page.verify_account_mismatch_error)
    assert not await bill_pay_page.is_payment_complete(timeout=2000)


@pytest.mark.regression
@pytest.mark.xfail(
    reason="BUG: TC-061 -- Bill Pay accepts an amount exceeding the "
    "available balance instead of rejecting it. Same root-cause pattern "
    "as BUG-003/BUG-004 (Transfer Funds) -- balance/amount validation is "
    "missing consistently across money-movement features, not just "
    "Transfer. Logged in test case workbook, Bill Pay module, TC-061 "
    "(Bug ID BUG-005).",
    strict=True,
)
async def test_bill_pay_with_amount_exceeding_balance(page, bill_pay_page, logged_in_user):
    """TC-061: Bill Pay with amount exceeding available balance.

    A brand-new checking account starts with a $100 balance, so
    999999 always exceeds it regardless of run order.
    Expected: payment is rejected.
    """
    await bill_pay_page.open()
    await bill_pay_page.pay_bill(amount="999999")

    assert not await bill_pay_page.is_payment_complete(), (
        "A payment exceeding available balance should be rejected, not completed"
    )


@pytest.mark.regression
@pytest.mark.xfail(
    reason="BUG: TC-062 -- Bill Pay accepts a negative amount instead of "
    "rejecting it. Client-side validation only checks that Amount parses "
    "as a number, not that it's positive; the server accepts it too. "
    "Logged in test case workbook, Bill Pay module, TC-062.",
    strict=True,
)
async def test_bill_pay_with_negative_amount(page, bill_pay_page, logged_in_user):
    """TC-062a: Bill Pay with a negative amount. Expected: rejected."""
    await bill_pay_page.open()
    await bill_pay_page.pay_bill(amount="-20")

    assert not await bill_pay_page.is_payment_complete(), (
        "A negative-amount payment should be rejected, not completed"
    )


@pytest.mark.regression
@pytest.mark.xfail(
    reason="BUG: TC-062 -- Bill Pay accepts a zero amount instead of "
    "rejecting it. Same root cause as the negative-amount case: Amount "
    "validation only checks it parses as a number. Logged in test case "
    "workbook, Bill Pay module, TC-062.",
    strict=True,
)
async def test_bill_pay_with_zero_amount(page, bill_pay_page, logged_in_user):
    """TC-062b: Bill Pay with a zero amount. Expected: rejected."""
    await bill_pay_page.open()
    await bill_pay_page.pay_bill(amount="0")

    assert not await bill_pay_page.is_payment_complete(), (
        "A zero-amount payment should be rejected, not completed"
    )


@pytest.mark.regression
async def test_bill_pay_with_non_numeric_account_number(page, bill_pay_page, logged_in_user):
    """TC-063a: Bill Pay with non-numeric Account #.

    Unlike Zip/Phone (see test_bill_pay_with_non_numeric_zip_and_phone),
    Account # and Verify Account # ARE validated client-side — the page
    parses them with parseFloat and rejects non-numeric input.
    """
    await bill_pay_page.open()
    await bill_pay_page.pay_bill(account_number="abc", verify_account="abc")

    assert await bill_pay_page.is_visible(bill_pay_page.account_invalid_error)
    assert not await bill_pay_page.is_payment_complete(timeout=2000)


@pytest.mark.sanity
@pytest.mark.regression
async def test_bill_pay_with_non_numeric_zip_and_phone(page, bill_pay_page, logged_in_user):
    """TC-063b: Bill Pay with non-numeric Zip Code and Phone Number.

    Confirmed live: Zip and Phone only get a "non-empty" check in the
    page's own validate() function — no format/numeric validation
    exists for either field, so a payment with letters in both still
    completes. Documents a validation gap (not a functional bug, since
    the manual test's Expected Result explicitly anticipates this
    outcome: "note actual acceptance if any").
    """
    await bill_pay_page.open()
    await bill_pay_page.pay_bill(zip_code="ABCDE", phone="call-me-maybe")

    assert await bill_pay_page.is_payment_complete(), (
        "Zip/Phone have no format validation — payment is expected to "
        "go through despite non-numeric input"
    )


@pytest.mark.regression
async def test_bill_pay_with_xss_in_payee_name(page, bill_pay_page, logged_in_user):
    """TC-064: Bill Pay with special characters/XSS in Payee Name.

    Confirmed live: a <script> payload in Payee Name gets a 403 from
    services_proxy/bank/billpay (blocked upstream, not stored or
    reflected), which the page surfaces as its generic error banner.
    A security-positive result, not a bug.
    """
    await bill_pay_page.open()
    await bill_pay_page.pay_bill(name="<script>alert(1)</script>")

    assert await bill_pay_page.is_error_shown(), (
        "Expected the payload to be blocked (generic error banner), not processed"
    )
    assert not await bill_pay_page.is_payment_complete(timeout=2000)


@pytest.mark.sanity
@pytest.mark.regression
async def test_bill_payment_reflected_in_account_activity(
    page, bill_pay_page, find_transactions_page, dashboard_page, logged_in_user
):
    """TC-065: Verify a completed bill payment is reflected in account
    activity, via Find Transactions (reusing that module rather than
    hitting the internal API directly, to stay within UI-driven
    coverage).

    Confirmed live: the resulting transaction's description is exactly
    'Bill Payment to <payee name>', type Debit, for the paid amount.
    Uses get_transactions_after() since this search runs immediately
    after the payment — the shared ParaBank demo backend can have
    read-after-write lag, which surfaces as the phantom-row rendering
    defect documented on FindTransactionsPage; a retry resolves it.
    """
    account_numbers = await dashboard_page.get_account_numbers()
    checking_account_id = account_numbers[0]

    await bill_pay_page.open()
    await bill_pay_page.pay_bill(name="Acme Corp", amount="42")
    assert await bill_pay_page.is_payment_complete()

    await find_transactions_page.open()
    await find_transactions_page.select_account(checking_account_id)
    transactions = await find_transactions_page.get_transactions_after(
        lambda: find_transactions_page.find_by_amount("42"), account_id=checking_account_id
    )

    assert any(
        t["description"] == "Bill Payment to Acme Corp" and t["debit"] == "$42.00"
        for t in transactions
    ), "Expected the $42 bill payment debit to appear in account activity"
