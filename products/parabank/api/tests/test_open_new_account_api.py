import pytest

from products.parabank.api.endpoints.parabank_api import ACCOUNT_TYPE_SAVINGS


async def test_create_account_opens_a_new_savings_account(parabank_api, customer_with_checking):
    response = await parabank_api.create_account(
        customer_with_checking["id"], ACCOUNT_TYPE_SAVINGS, customer_with_checking["checking_id"]
    )

    match response.status_code:
        case 200:
            new_account = response.json()
            assert new_account["type"] == "SAVINGS"
            assert new_account["customerId"] == customer_with_checking["id"]
            assert new_account["id"] != customer_with_checking["checking_id"]
        case other:
            pytest.fail(f"Expected 200 opening a savings account, got {other}: {response.text[:300]}")


async def test_new_account_appears_in_the_customer_account_list(parabank_api, customer_with_two_accounts):
    response = await parabank_api.get_customer_accounts(customer_with_two_accounts["id"])

    match response.status_code:
        case 200:
            account_ids = {account["id"] for account in response.json()}
            assert customer_with_two_accounts["checking_id"] in account_ids
            assert customer_with_two_accounts["savings_id"] in account_ids
        case other:
            pytest.fail(f"Expected 200 listing customer accounts, got {other}: {response.text[:300]}")


async def test_opening_an_account_debits_the_100_minimum_balance_from_the_funding_account(
    parabank_api, customer_with_checking
):
    """ParaBank funds every newly opened account with a $100 minimum
    balance, debited from the account that opened it (confirmed
    live) — the createAccount API never takes an explicit amount.

    The createAccount response itself reports the new account's
    balance as 0 (confirmed live) — the $100 credit lands slightly
    after, so this asserts it via a follow-up GET rather than off the
    create response.
    """
    before = (await parabank_api.get_account(customer_with_checking["checking_id"])).json()["balance"]

    create_response = await parabank_api.create_account(
        customer_with_checking["id"], ACCOUNT_TYPE_SAVINGS, customer_with_checking["checking_id"]
    )

    match create_response.status_code:
        case 200:
            new_account_id = create_response.json()["id"]
            after = (await parabank_api.get_account(customer_with_checking["checking_id"])).json()["balance"]
            new_account_balance = (await parabank_api.get_account(new_account_id)).json()["balance"]
            assert new_account_balance == 100.00
            assert after == before - 100.00
        case other:
            pytest.fail(f"Expected 200 opening a funded account, got {other}: {create_response.text[:300]}")
