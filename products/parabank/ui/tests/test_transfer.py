import pytest


@pytest.mark.smoke
@pytest.mark.sanity
@pytest.mark.regression
async def test_transfer_valid_amount_between_own_accounts(page, transfer_page, funded_user_two_accounts):
    """TC-050: Transfer valid amount between own accounts (happy path).

    from_account_id is intentionally omitted — ParaBank auto-selects
    the checking account (your only other account) as the default
    funding source, confirmed via a real codegen recording.
    """
    await transfer_page.open()
    await transfer_page.transfer(
        amount="50",
        to_account_id=funded_user_two_accounts["savings_account_id"],
    )

    assert await transfer_page.is_transfer_complete(), (
        "Expected a 'Transfer Complete!' confirmation for a valid transfer"
    )


@pytest.mark.regression
@pytest.mark.xfail(
    reason="BUG: TC-051 -- Transfer Funds accepts an amount exceeding the "
    "available balance instead of rejecting it. ParaBank's demo backend "
    "does not enforce this validation server-side. Confirmed reproducible "
    "in headless mode. Logged in test case workbook, Transfer Funds "
    "module, TC-051.",
    strict=True,
)
async def test_transfer_amount_exceeding_balance(page, transfer_page, funded_user_two_accounts):
    """TC-051: Transfer with amount exceeding available balance.

    A brand-new checking account starts with a $100 balance, so
    999999 always exceeds it regardless of run order.
    Expected: transfer is rejected.
    """
    await transfer_page.open()
    await transfer_page.transfer(
        amount="999999",
        to_account_id=funded_user_two_accounts["savings_account_id"],
    )

    assert not await transfer_page.is_transfer_complete(), (
        "A transfer exceeding available balance should be rejected, not completed"
    )


@pytest.mark.regression
@pytest.mark.xfail(
    reason="BUG: TC-053 -- Transfer Funds accepts a negative amount instead "
    "of rejecting it. ParaBank's demo backend does not enforce this "
    "validation server-side. Confirmed reproducible in headless mode. "
    "Logged in test case workbook, Transfer Funds module, TC-053.",
    strict=True,
)
async def test_transfer_negative_amount(page, transfer_page, funded_user_two_accounts):
    """TC-053: Transfer negative amount.

    Expected: transfer is rejected.
    """
    await transfer_page.open()
    await transfer_page.transfer(
        amount="-50",
        to_account_id=funded_user_two_accounts["savings_account_id"],
    )

    assert not await transfer_page.is_transfer_complete(), (
        "A transfer with a negative amount should be rejected, not completed"
    )
