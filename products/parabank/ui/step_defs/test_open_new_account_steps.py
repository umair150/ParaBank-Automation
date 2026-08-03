"""TS_03 Open New Account — step definitions.

Calls OpenNewAccountPage/TransferPage/DashboardPage methods only.

Unlike the original isolated-fixture tests (each starting from a
single-account user), this feature runs inside the shared regression
session, so every scenario here explicitly passes `from_account_id`
using the Checking account id captured by the very first scenario
(single-account precondition) — relying on ParaBank's "auto-select the
only account" default would be ambiguous once more than one account
exists.
"""

import re

from pytest_bdd import scenario, given, when, then

from framework.utils.sync_bridge import async_step


@scenario("open_new_account.feature", "Open a new account without selecting a From Account")
def test_open_account_without_selecting_from_account():
    pass


@scenario("open_new_account.feature", "Open a new Checking account with sufficient funds")
def test_open_checking_account_with_sufficient_funds():
    pass


@scenario("open_new_account.feature", "Open a new Savings account")
def test_open_savings_account():
    pass


@scenario("open_new_account.feature", "Open a new account with insufficient funds in the source account")
def test_open_account_with_insufficient_funding_balance():
    pass


@scenario("open_new_account.feature", "Open new account and verify it appears in Accounts Overview")
def test_new_account_appears_in_accounts_overview():
    pass


@scenario("open_new_account.feature", "Cancel without submitting creates no account")
def test_cancel_without_submitting_creates_no_account():
    pass


@given(
    "the user has exactly one existing account",
    target_fixture="from_account_option_count",
)
@async_step
async def note_single_account(open_new_account_page, bdd_context):
    await open_new_account_page.open()
    await open_new_account_page.account_type_select.select_option(
        open_new_account_page.ACCOUNT_TYPE_VALUES["SAVINGS"]
    )
    await open_new_account_page.wait_for_from_account_options("SAVINGS")
    first_option = open_new_account_page.from_account_select.locator("option").first
    if "checking_account_id" not in bdd_context:
        bdd_context["checking_account_id"] = await first_option.get_attribute("value")
    return await open_new_account_page.from_account_select.locator("option").count()


@when("the user opens a new Savings account without choosing a From Account")
@async_step
async def submit_open_account_default_from(open_new_account_page):
    await open_new_account_page.click(open_new_account_page.open_account_button)
    await open_new_account_page.confirmation_heading.wait_for(state="visible")


@then("the From Account dropdown had exactly one option for this single-account user")
@async_step
async def assert_single_from_account_option(from_account_option_count):
    assert from_account_option_count == 1, (
        f"Expected exactly one funding account option for a single-account "
        f"user, found {from_account_option_count}"
    )


@then("the account is opened successfully")
@async_step
async def assert_account_opened(open_new_account_page):
    assert await open_new_account_page.is_visible(open_new_account_page.confirmation_heading)


@when(
    "the user opens a new Checking account funded from their existing Checking account",
    target_fixture="new_account_number",
)
@async_step
async def open_checking_account(open_new_account_page, bdd_context):
    await open_new_account_page.open()
    return await open_new_account_page.open_new_account(
        account_type="CHECKING", from_account_id=bdd_context["checking_account_id"]
    )


@when(
    "the user opens a new Savings account funded from their existing Checking account",
    target_fixture="new_account_number",
)
@async_step
async def open_savings_account(open_new_account_page, bdd_context):
    await open_new_account_page.open()
    number = await open_new_account_page.open_new_account(
        account_type="SAVINGS", from_account_id=bdd_context["checking_account_id"]
    )
    bdd_context["savings_account_id"] = number
    return number


@then("a numeric new account number is returned")
@async_step
async def assert_numeric_account_number(new_account_number):
    assert re.fullmatch(r"\d+", new_account_number), (
        f"Expected a numeric new account number, got {new_account_number!r}"
    )


@then("the new Savings account is stored for use in later scenarios")
@async_step
async def assert_savings_stored(bdd_context, new_account_number):
    assert bdd_context["savings_account_id"] == new_account_number


@when("the user transfers an amount exceeding the balance out of their Checking account")
@async_step
async def drain_checking_account(transfer_page, bdd_context):
    await transfer_page.open()
    await transfer_page.transfer(
        amount="999999",
        to_account_id=bdd_context["savings_account_id"],
        from_account_id=bdd_context["checking_account_id"],
    )
    assert await transfer_page.is_transfer_complete()


@when(
    "the user opens a new Checking account funded from the now-negative Checking account",
    target_fixture="new_account_number",
)
@async_step
async def open_checking_from_negative_account(open_new_account_page, bdd_context):
    await open_new_account_page.open()
    return await open_new_account_page.open_new_account(
        account_type="CHECKING", from_account_id=bdd_context["checking_account_id"]
    )


@when("the user views Accounts Overview", target_fixture="account_numbers")
@async_step
async def view_accounts_overview(dashboard_page):
    return await dashboard_page.get_account_numbers()


@then("the new account number is listed among the user's accounts")
@async_step
async def assert_new_account_listed(new_account_number, account_numbers):
    assert new_account_number in account_numbers, (
        f"Expected new account {new_account_number} to appear in Accounts "
        f"Overview, got {account_numbers}"
    )


@given("the user notes the current list of account numbers", target_fixture="accounts_before")
@async_step
async def note_accounts_before(dashboard_page):
    return await dashboard_page.get_account_numbers()


@when("the user selects the Savings account type but navigates to Accounts Overview instead of submitting")
@async_step
async def select_type_then_navigate_away(open_new_account_page, dashboard_page):
    await open_new_account_page.open()
    await open_new_account_page.select_account_type("SAVINGS")
    await dashboard_page.open()


@then("the list of account numbers is unchanged")
@async_step
async def assert_account_list_unchanged(dashboard_page, accounts_before):
    accounts_after = await dashboard_page.get_account_numbers()
    assert accounts_after == accounts_before, (
        f"Expected no new account without submitting; before={accounts_before}, "
        f"after={accounts_after}"
    )
