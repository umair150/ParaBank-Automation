import pytest


async def test_transfer_moves_money_between_two_accounts(parabank_api, customer_with_two_accounts):
    checking_id = customer_with_two_accounts["checking_id"]
    savings_id = customer_with_two_accounts["savings_id"]
    checking_before = (await parabank_api.get_account(checking_id)).json()["balance"]
    savings_before = (await parabank_api.get_account(savings_id)).json()["balance"]

    response = await parabank_api.transfer_funds(checking_id, savings_id, 50)

    match response.status_code:
        case 200:
            checking_after = (await parabank_api.get_account(checking_id)).json()["balance"]
            savings_after = (await parabank_api.get_account(savings_id)).json()["balance"]
            assert checking_after == checking_before - 50
            assert savings_after == savings_before + 50
        case other:
            pytest.fail(f"Expected 200 transferring funds, got {other}: {response.text[:300]}")


async def test_transfer_to_an_unknown_account_is_rejected(parabank_api, customer_with_checking):
    response = await parabank_api.transfer_funds(customer_with_checking["checking_id"], 999999999, 10)

    match response.status_code:
        case 400:
            assert "Could not find account" in response.text
        case 200:
            pytest.fail(f"Expected transfer to an unknown account to be rejected, but got 200: {response.text[:300]}")
        case other:
            pytest.fail(f"Unexpected status code {other} for transfer to an unknown account: {response.text[:300]}")


async def test_transfer_is_not_blocked_by_insufficient_balance(parabank_api, customer_with_two_accounts):
    """ParaBank's transfer endpoint does not validate the source
    account's balance (confirmed live): a transfer for far more than
    the account holds still succeeds and overdraws it. This test
    documents that real, observed behavior rather than the balance
    check a production bank would have.
    """
    checking_id = customer_with_two_accounts["checking_id"]
    savings_id = customer_with_two_accounts["savings_id"]
    checking_before = (await parabank_api.get_account(checking_id)).json()["balance"]
    huge_amount = checking_before + 1_000_000

    response = await parabank_api.transfer_funds(checking_id, savings_id, huge_amount)

    match response.status_code:
        case 200:
            checking_after = (await parabank_api.get_account(checking_id)).json()["balance"]
            assert checking_after == checking_before - huge_amount
            assert checking_after < 0
        case other:
            pytest.fail(f"Expected 200 (no balance check) overdrawing the account, got {other}: {response.text[:300]}")


async def test_deposit_increases_the_account_balance(parabank_api, customer_with_checking):
    checking_id = customer_with_checking["checking_id"]
    before = (await parabank_api.get_account(checking_id)).json()["balance"]

    response = await parabank_api.deposit(checking_id, 25)

    match response.status_code:
        case 200:
            assert "Successfully deposited" in response.text
            after = (await parabank_api.get_account(checking_id)).json()["balance"]
            assert after == before + 25
        case other:
            pytest.fail(f"Expected 200 depositing funds, got {other}: {response.text[:300]}")


async def test_withdraw_decreases_the_account_balance(parabank_api, customer_with_checking):
    checking_id = customer_with_checking["checking_id"]
    before = (await parabank_api.get_account(checking_id)).json()["balance"]

    response = await parabank_api.withdraw(checking_id, 10)

    match response.status_code:
        case 200:
            assert "Successfully withdrew" in response.text
            after = (await parabank_api.get_account(checking_id)).json()["balance"]
            assert after == before - 10
        case other:
            pytest.fail(f"Expected 200 withdrawing funds, got {other}: {response.text[:300]}")
