"""TS_05 Fund Transfer — step definitions.

Calls TransferPage methods only. Explicitly passes from_account_id
(the shared Checking account captured in Open New Account) rather than
relying on ParaBank's "auto-select the only account" default, since by
this point in the regression run the user has several accounts.
"""

import pytest
from pytest_bdd import scenario, when, then, parsers

from framework.utils.sync_bridge import async_step


@scenario("fund_transfer.feature", "Transfer a valid amount between own accounts")
def test_transfer_valid_amount_between_own_accounts():
    pass


@pytest.mark.xfail(
    reason="BUG: TC-051/TC-053 -- Transfer Funds accepts an amount exceeding "
    "the available balance or a negative amount instead of rejecting it. "
    "ParaBank's demo backend does not enforce this validation server-side. "
    "Confirmed reproducible in headless mode. Logged in test case workbook, "
    "Transfer Funds module, TC-051 / TC-053.",
    strict=True,
)
@scenario("fund_transfer.feature", "Transfer Funds incorrectly accepts an invalid amount")
def test_transfer_invalid_amount():
    pass


@when(parsers.parse('the user transfers "{amount}" from their Checking account to their Savings account'))
@async_step
async def do_transfer(transfer_page, bdd_context, amount):
    await transfer_page.open()
    await transfer_page.transfer(
        amount=amount,
        to_account_id=bdd_context["savings_account_id"],
        from_account_id=bdd_context["checking_account_id"],
    )


@then("the transfer completes successfully")
@async_step
async def assert_transfer_complete(transfer_page):
    assert await transfer_page.is_transfer_complete(), (
        "Expected a 'Transfer Complete!' confirmation for a valid transfer"
    )


@then("the transfer should be rejected")
@async_step
async def assert_transfer_rejected(transfer_page):
    assert not await transfer_page.is_transfer_complete(), (
        "A transfer with an invalid amount should be rejected, not completed"
    )
