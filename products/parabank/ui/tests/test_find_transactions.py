import datetime

import pytest


@pytest.mark.smoke
@pytest.mark.sanity
@pytest.mark.regression
async def test_find_transaction_by_amount(page, find_transactions_page, funded_user_with_known_transaction):
    """TC-060: Find Transactions by Amount (happy path).

    Opening the second (Savings) account in the fixture debits the
    checking account exactly $100.00 ("Funds Transfer Sent") — search
    checking for amount 100 and confirm the one row returned is
    actually that transaction (not just that the count is 1).
    """
    await find_transactions_page.open()
    await find_transactions_page.select_account(funded_user_with_known_transaction["checking_account_id"])
    await find_transactions_page.find_by_amount("100")
    await find_transactions_page.wait_for_response()

    transactions = await find_transactions_page.get_transactions()
    assert len(transactions) == 1, "Expected exactly one $100 transaction on the checking account"
    assert transactions[0]["description"] == "Funds Transfer Sent"
    assert transactions[0]["debit"] == "$100.00"


@pytest.mark.sanity
@pytest.mark.regression
async def test_find_transaction_by_id(page, find_transactions_page, funded_user_with_known_transaction):
    """TC-061: Find Transactions by Transaction ID (happy path).

    ID search is global, not scoped to the selected account — confirmed
    from the page's own JS, which hits
    services_proxy/bank/transactions/{id} directly. Looks up the real
    transaction via the amount search first, then confirms Find by ID
    returns that exact same record (matching ID, not just a matching
    row count).
    """
    await find_transactions_page.open()
    await find_transactions_page.select_account(funded_user_with_known_transaction["checking_account_id"])
    await find_transactions_page.find_by_amount("100")
    await find_transactions_page.wait_for_response()
    expected = (await find_transactions_page.get_transactions())[0]

    await find_transactions_page.open()
    await find_transactions_page.find_by_transaction_id(expected["id"])
    await find_transactions_page.wait_for_response()

    transactions = await find_transactions_page.get_transactions()
    assert len(transactions) == 1, f"Expected transaction {expected['id']} to be found by ID"
    assert transactions[0]["id"] == expected["id"]
    assert transactions[0]["description"] == "Funds Transfer Sent"
    assert transactions[0]["debit"] == "$100.00"


@pytest.mark.sanity
@pytest.mark.regression
async def test_find_transaction_by_date(page, find_transactions_page, funded_user_with_known_transaction):
    """TC-062: Find Transactions by Date (happy path).

    The known $100 transaction is dated today, so searching checking
    by today's date should return it, and its content should match.
    """
    today = datetime.date.today().strftime("%m-%d-%Y")

    await find_transactions_page.open()
    await find_transactions_page.select_account(funded_user_with_known_transaction["checking_account_id"])
    await find_transactions_page.find_by_date(today)
    await find_transactions_page.wait_for_response()

    transactions = await find_transactions_page.get_transactions()
    assert len(transactions) >= 1, "Expected at least the known $100 transaction for today's date"
    assert any(
        t["description"] == "Funds Transfer Sent" and t["debit"] == "$100.00"
        for t in transactions
    ), "Expected the known $100 debit to be among today's results"


@pytest.mark.sanity
@pytest.mark.regression
async def test_find_transaction_by_date_range(page, find_transactions_page, funded_user_with_known_transaction):
    """TC-065: Find Transactions by Date Range (happy path).

    A range of today-to-today should return the same known $100
    transaction as the single-date search.
    """
    today = datetime.date.today().strftime("%m-%d-%Y")

    await find_transactions_page.open()
    await find_transactions_page.select_account(funded_user_with_known_transaction["checking_account_id"])
    await find_transactions_page.find_by_date_range(today, today)
    await find_transactions_page.wait_for_response()

    transactions = await find_transactions_page.get_transactions()
    assert any(
        t["description"] == "Funds Transfer Sent" and t["debit"] == "$100.00"
        for t in transactions
    ), "Expected the known $100 debit to be among the date-range results"


@pytest.mark.sanity
@pytest.mark.regression
async def test_find_transaction_by_amount_with_no_match(page, find_transactions_page, funded_user_with_known_transaction):
    """TC-066: Find Transactions by Amount with no matching transaction.

    Confirmed live behavior: unlike a nonexistent transaction ID (which
    errors), an amount with no matches returns a normal, empty result
    table — not the #errorContainer. Uses get_transactions_after()
    since this search sometimes lands right after account setup, which
    can trigger the read-after-write phantom-row defect documented on
    FindTransactionsPage — a plain retry resolves it.
    """
    checking_account_id = funded_user_with_known_transaction["checking_account_id"]
    await find_transactions_page.open()
    await find_transactions_page.select_account(checking_account_id)
    transactions = await find_transactions_page.get_transactions_after(
        lambda: find_transactions_page.find_by_amount("54321"), account_id=checking_account_id
    )

    assert not await find_transactions_page.is_error_shown(), (
        "A non-matching amount should show an empty result, not an error"
    )
    assert transactions == []


@pytest.mark.sanity
@pytest.mark.regression
async def test_find_transaction_by_date_with_no_match(page, find_transactions_page, funded_user_with_known_transaction):
    """TC-067: Find Transactions by Date with no matching transaction.

    Same "empty result, not an error" behavior as the no-match amount
    case, confirmed live for a date (yesterday) with no transactions.
    Uses get_transactions_after() for the same read-after-write-lag
    reason as the no-match amount case above.
    """
    yesterday = (datetime.date.today() - datetime.timedelta(days=1)).strftime("%m-%d-%Y")

    checking_account_id = funded_user_with_known_transaction["checking_account_id"]
    await find_transactions_page.open()
    await find_transactions_page.select_account(checking_account_id)
    transactions = await find_transactions_page.get_transactions_after(
        lambda: find_transactions_page.find_by_date(yesterday), account_id=checking_account_id
    )

    assert not await find_transactions_page.is_error_shown(), (
        "A non-matching date should show an empty result, not an error"
    )
    assert transactions == []


@pytest.mark.regression
@pytest.mark.xfail(
    reason="BUG: TC-063 -- Find Transactions by a well-formed but "
    "nonexistent Transaction ID now silently renders an empty "
    "Transaction Results table instead of the generic error banner "
    "this test case originally documented. Confirmed not a retry-able "
    "flake: reproduced identically across two independent attempts "
    "(fresh page reload + resubmit) in the same run. Either ParaBank's "
    "behavior changed since that original observation or it's newly "
    "inconsistent — needs a decision on which behavior TC-063 should "
    "actually assert going forward.",
    strict=True,
)
async def test_find_transaction_with_nonexistent_id_shows_error(page, find_transactions_page, funded_user_with_known_transaction):
    """TC-063: Find Transactions with a well-formed but nonexistent
    Transaction ID.

    Originally documented live behavior: a numeric ID that parses but
    matches no transaction returns a non-404 server error, so the page
    shows its generic #errorContainer rather than an empty result
    table — this is the opposite of the no-match amount/date cases
    above, which is exactly why both are worth covering. See the
    xfail reason above: that behavior no longer reproduces.
    """
    await find_transactions_page.open()
    await find_transactions_page.find_by_transaction_id("999999999")
    await find_transactions_page.wait_for_response()

    assert await find_transactions_page.is_error_shown(), (
        "Expected the generic error banner for a nonexistent transaction ID"
    )


@pytest.mark.regression
async def test_find_transaction_with_blank_id_is_rejected_client_side(page, find_transactions_page, funded_user_with_known_transaction):
    """TC-064: Find by Transaction ID with a blank ID.

    Expected: rejected client-side ("Invalid transaction ID") before
    any request is sent — no server round trip, form stays visible.
    """
    await find_transactions_page.open()
    await find_transactions_page.find_by_transaction_id("")

    assert await find_transactions_page.get_transaction_id_error() == "Invalid transaction ID"
    assert await find_transactions_page.is_visible(find_transactions_page.transaction_id_input)


@pytest.mark.regression
async def test_find_transaction_with_malformed_date_is_rejected_client_side(page, find_transactions_page, funded_user_with_known_transaction):
    """TC-068: Find by Date with a malformed date string.

    Expected/confirmed live behavior: rejected client-side ("Invalid
    date format") before any request is sent, same as the blank
    Transaction ID case.
    """
    await find_transactions_page.open()
    await find_transactions_page.find_by_date("not-a-date")

    assert await find_transactions_page.get_date_error() == "Invalid date format"
    assert not await find_transactions_page.is_visible(find_transactions_page.result_container)
