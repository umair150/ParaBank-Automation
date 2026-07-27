import re

import pytest


@pytest.mark.smoke
@pytest.mark.sanity
@pytest.mark.regression
def test_open_checking_account_with_sufficient_funds(page, open_new_account_page, logged_in_user):
    """TC-044: Open new Checking account with sufficient funds (happy path)."""
    open_new_account_page.open()
    account_number = open_new_account_page.open_new_account(account_type="CHECKING")

    assert re.fullmatch(r"\d+", account_number), (
        f"Expected a numeric new account number, got {account_number!r}"
    )


@pytest.mark.sanity
@pytest.mark.regression
def test_open_savings_account(page, open_new_account_page, logged_in_user):
    """TC-045: Open new Savings account (happy path)."""
    open_new_account_page.open()
    account_number = open_new_account_page.open_new_account(account_type="SAVINGS")

    assert re.fullmatch(r"\d+", account_number), (
        f"Expected a numeric new account number, got {account_number!r}"
    )


@pytest.mark.regression
def test_open_account_with_insufficient_funding_balance(
    page, open_new_account_page, transfer_page, funded_user_with_known_transaction
):
    """TC-046: Open new account with insufficient funds in the source account.

    ParaBank demo checking accounts start with a shared-pool balance
    that isn't guaranteed to be $0 (confirmed live it varies, e.g.
    $515.50), so this deliberately drains the checking account to
    deeply negative first via a large transfer — reusing the already
    -confirmed Transfer Funds bug (TC-051: over-balance transfers are
    accepted) to reliably force an insufficient-funds precondition,
    rather than depending on luck.

    Confirmed live: opening a new account funded from that
    deeply-negative checking account still succeeds. Matches this row's
    own hedge wording ("ParaBank demo may allow it regardless") —
    documented as an observation/gap consistent with BUG-003/004/005,
    not asserted as a hard failure here.
    """
    checking_id = funded_user_with_known_transaction["checking_account_id"]
    savings_id = funded_user_with_known_transaction["savings_account_id"]

    transfer_page.open()
    transfer_page.transfer(amount="999999", to_account_id=savings_id, from_account_id=checking_id)
    assert transfer_page.is_transfer_complete()

    open_new_account_page.open()
    account_number = open_new_account_page.open_new_account(
        account_type="CHECKING", from_account_id=checking_id
    )

    assert re.fullmatch(r"\d+", account_number), (
        "Expected the account to open even though the funding account's "
        "balance is deeply negative — no minimum-balance validation exists, "
        "consistent with the money-movement bugs already logged elsewhere"
    )


@pytest.mark.sanity
@pytest.mark.regression
def test_open_account_without_selecting_from_account(page, open_new_account_page, logged_in_user):
    """TC-047: Open new account without selecting a 'From' account
    (single-account user).

    Confirms the default-selection behavior explicitly: the From
    Account dropdown has exactly one option (the user's only existing
    account) and is never touched, yet the account still opens
    successfully — ParaBank auto-selects it.
    """
    open_new_account_page.open()
    open_new_account_page.account_type_select.select_option(
        open_new_account_page.ACCOUNT_TYPE_VALUES["SAVINGS"]
    )
    open_new_account_page.wait_for_from_account_options("SAVINGS")

    option_count = open_new_account_page.from_account_select.locator("option").count()
    assert option_count == 1, (
        f"Expected exactly one funding account option for a single-account "
        f"user, found {option_count}"
    )

    open_new_account_page.click(open_new_account_page.open_account_button)
    open_new_account_page.confirmation_heading.wait_for(state="visible")


@pytest.mark.sanity
@pytest.mark.regression
def test_new_account_appears_in_accounts_overview(page, open_new_account_page, dashboard_page, logged_in_user):
    """TC-048: Open new account and verify it appears in Accounts Overview."""
    open_new_account_page.open()
    new_account_number = open_new_account_page.open_new_account(account_type="SAVINGS")

    account_numbers = dashboard_page.get_account_numbers()
    assert new_account_number in account_numbers, (
        f"Expected new account {new_account_number} to appear in Accounts "
        f"Overview, got {account_numbers}"
    )


@pytest.mark.regression
def test_cancel_without_submitting_creates_no_account(page, open_new_account_page, dashboard_page, logged_in_user):
    """TC-049: Cancel / navigate away mid Open-New-Account flow.

    Selects an account type but navigates to Accounts Overview instead
    of clicking submit — expected: no new account is created, so the
    account count stays unchanged.
    """
    accounts_before = dashboard_page.get_account_numbers()

    open_new_account_page.open()
    open_new_account_page.select_account_type("SAVINGS")
    dashboard_page.open()

    accounts_after = dashboard_page.get_account_numbers()
    assert accounts_after == accounts_before, (
        f"Expected no new account without submitting; before={accounts_before}, "
        f"after={accounts_after}"
    )
