"""TS_07 Find Transactions — step definitions.

Calls FindTransactionsPage methods only. The "by amount" scenario
asserts "at least one match" rather than "exactly one" — see the
comment at the top of find_transactions.feature for why: in this
shared, long-running session several $100 account-opening transactions
can exist by the time this feature runs, unlike the original isolated
fixture, which guaranteed exactly one.
"""

import datetime

import pytest
from pytest_bdd import scenario, given, when, then, parsers

from framework.utils.retry import retry_once


def _open_find_transactions(find_transactions_page):
    """A bare find_transactions_page.open() occasionally raced a slow
    render on the shared public demo instance, leaving #amount /
    #transactionDate briefly not-visible right after navigation —
    waiting for the search form itself confirms the page has actually
    finished rendering before any field is touched."""
    find_transactions_page.open()
    find_transactions_page.amount_input.wait_for(state="visible", timeout=15000)


def _search_with_fresh_retry(find_transactions_page, bdd_context, do_search):
    """A "genuine no-match" search (e.g. amount 54321, which will never
    match anything) reliably triggers the phantom-'undefined'-row quirk
    FindTransactionsPage.get_transactions_after() already documents and
    retries for. That built-in retry re-runs the search WITHOUT
    re-navigating, but findtrans.htm's own JS calls
    `$('#formContainer').hide()` as soon as ANY search resolves — so
    the retry ends up trying to fill an invisible field. Re-opening the
    page fresh before each attempt (still only calling
    FindTransactionsPage's own existing public methods) works around
    that without touching the page object itself.
    """
    for _ in range(4):
        _open_find_transactions(find_transactions_page)
        find_transactions_page.select_account(bdd_context["checking_account_id"])
        do_search()
        find_transactions_page.wait_for_response()
        transactions = find_transactions_page.get_transactions()
        if not any(t["id"] == "undefined" for t in transactions):
            return transactions
    return transactions


@scenario("find_transactions.feature", "Find Transactions by Amount")
def test_find_transaction_by_amount():
    pass


@scenario("find_transactions.feature", "Find Transactions by Transaction ID")
def test_find_transaction_by_id():
    pass


@scenario("find_transactions.feature", "Find Transactions by Date")
def test_find_transaction_by_date():
    pass


@scenario("find_transactions.feature", "Find Transactions by Date Range")
def test_find_transaction_by_date_range():
    pass


@scenario("find_transactions.feature", "Find Transactions by Amount with no matching transaction")
def test_find_transaction_by_amount_with_no_match():
    pass


@scenario("find_transactions.feature", "Find Transactions by Date with no matching transaction")
def test_find_transaction_by_date_with_no_match():
    pass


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
@scenario("find_transactions.feature", "Find Transactions with a well-formed but nonexistent Transaction ID")
def test_find_transaction_with_nonexistent_id_shows_error():
    pass


@scenario("find_transactions.feature", "Find by Transaction ID with a blank ID")
def test_find_transaction_with_blank_id_is_rejected_client_side():
    pass


@scenario("find_transactions.feature", "Find by Date with a malformed date string")
def test_find_transaction_with_malformed_date_is_rejected_client_side():
    pass


@when(
    parsers.parse('the user searches their Checking account for transactions of amount "{amount}"'),
    target_fixture="found_transactions",
)
def search_by_amount(find_transactions_page, bdd_context, amount):
    return _search_with_fresh_retry(
        find_transactions_page, bdd_context, lambda: find_transactions_page.find_by_amount(amount)
    )


@given(
    parsers.parse('the user has located a known transaction by amount "{amount}"'),
    target_fixture="expected_transaction",
)
def locate_known_transaction(find_transactions_page, bdd_context, amount):
    def _search():
        _open_find_transactions(find_transactions_page)
        find_transactions_page.select_account(bdd_context["checking_account_id"])
        find_transactions_page.find_by_amount(amount)
        find_transactions_page.wait_for_response()
        return find_transactions_page.get_transactions()[0]

    return retry_once(_search)


@when("the user searches for that same transaction by its Transaction ID", target_fixture="found_transactions")
def search_by_known_id(find_transactions_page, expected_transaction):
    def _search():
        _open_find_transactions(find_transactions_page)
        find_transactions_page.find_by_transaction_id(expected_transaction["id"])
        find_transactions_page.wait_for_response()
        return find_transactions_page.get_transactions()

    return retry_once(_search)


@when(
    "the user searches their Checking account for transactions on today's date",
    target_fixture="found_transactions",
)
def search_by_today(find_transactions_page, bdd_context):
    today = datetime.date.today().strftime("%m-%d-%Y")

    def _search():
        _open_find_transactions(find_transactions_page)
        find_transactions_page.select_account(bdd_context["checking_account_id"])
        find_transactions_page.find_by_date(today)
        find_transactions_page.wait_for_response()
        return find_transactions_page.get_transactions()

    return retry_once(_search)


@when(
    "the user searches their Checking account for transactions from today to today",
    target_fixture="found_transactions",
)
def search_by_today_range(find_transactions_page, bdd_context):
    today = datetime.date.today().strftime("%m-%d-%Y")

    def _search():
        _open_find_transactions(find_transactions_page)
        find_transactions_page.select_account(bdd_context["checking_account_id"])
        find_transactions_page.find_by_date_range(today, today)
        find_transactions_page.wait_for_response()
        return find_transactions_page.get_transactions()

    return retry_once(_search)


@when(
    "the user searches their Checking account for transactions on yesterday's date",
    target_fixture="found_transactions",
)
def search_by_yesterday(find_transactions_page, bdd_context):
    yesterday = (datetime.date.today() - datetime.timedelta(days=1)).strftime("%m-%d-%Y")
    return _search_with_fresh_retry(
        find_transactions_page, bdd_context, lambda: find_transactions_page.find_by_date(yesterday)
    )


@when(parsers.parse('the user searches for Transaction ID "{transaction_id}"'))
def search_by_nonexistent_id(find_transactions_page, transaction_id):
    def _search():
        _open_find_transactions(find_transactions_page)
        find_transactions_page.find_by_transaction_id(transaction_id)
        find_transactions_page.wait_for_response()

    retry_once(_search)


@when("the user searches with a blank Transaction ID")
def search_by_blank_id(find_transactions_page):
    _open_find_transactions(find_transactions_page)
    find_transactions_page.find_by_transaction_id("")


@when(parsers.parse('the user searches with the malformed date "{date}"'))
def search_by_malformed_date(find_transactions_page, date):
    _open_find_transactions(find_transactions_page)
    find_transactions_page.find_by_date(date)


@then(parsers.parse('at least one "{description}" transaction of "{debit}" is found'))
def assert_at_least_one_match(found_transactions, description, debit):
    assert any(
        t["description"] == description and t["debit"] == debit
        for t in found_transactions
    ), f"Expected at least one {debit} {description} transaction, got {found_transactions}"


@then("exactly one transaction matching that ID is found")
def assert_exactly_one_by_id(found_transactions, expected_transaction):
    assert len(found_transactions) == 1, (
        f"Expected transaction {expected_transaction['id']} to be found by ID"
    )
    assert found_transactions[0]["id"] == expected_transaction["id"]


@then(parsers.parse('its description is "{description}" for "{debit}"'))
def assert_found_transaction_details(found_transactions, description, debit):
    assert found_transactions[0]["description"] == description
    assert found_transactions[0]["debit"] == debit


@then("no transactions are found")
def assert_no_transactions_found(found_transactions):
    assert found_transactions == []


@then("no error is shown")
def assert_no_error_shown(find_transactions_page):
    assert not find_transactions_page.is_error_shown(), (
        "A non-matching search should show an empty result, not an error"
    )


@then("a generic error banner is shown")
def assert_generic_error_shown(find_transactions_page):
    assert find_transactions_page.is_error_shown(), (
        "Expected the generic error banner for a nonexistent transaction ID"
    )


@then('an "Invalid transaction ID" validation error is shown')
def assert_invalid_transaction_id_error(find_transactions_page):
    assert find_transactions_page.get_transaction_id_error() == "Invalid transaction ID"


@then("the Transaction ID field remains visible")
def assert_transaction_id_field_visible(find_transactions_page):
    assert find_transactions_page.is_visible(find_transactions_page.transaction_id_input)


@then('an "Invalid date format" validation error is shown')
def assert_invalid_date_format_error(find_transactions_page):
    assert find_transactions_page.get_date_error() == "Invalid date format"


@then("no results panel is shown")
def assert_no_results_panel(find_transactions_page):
    assert not find_transactions_page.is_visible(find_transactions_page.result_container)
