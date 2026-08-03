from datetime import datetime

import pytest


async def test_get_transactions_lists_every_transaction_on_the_account(parabank_api, customer_with_two_accounts):
    checking_id = customer_with_two_accounts["checking_id"]
    savings_id = customer_with_two_accounts["savings_id"]
    await parabank_api.transfer_funds(checking_id, savings_id, 30)

    response = await parabank_api.get_transactions(checking_id)

    match response.status_code:
        case 200:
            transactions = response.json()
            assert len(transactions) >= 1
            assert all(t["accountId"] == checking_id for t in transactions)
            assert any(t["amount"] == 30 for t in transactions)
        case other:
            pytest.fail(f"Expected 200 listing transactions, got {other}: {response.text[:300]}")


async def test_get_transaction_by_id_returns_that_transaction(parabank_api, customer_with_two_accounts):
    checking_id = customer_with_two_accounts["checking_id"]
    savings_id = customer_with_two_accounts["savings_id"]
    await parabank_api.transfer_funds(checking_id, savings_id, 42)
    transactions = (await parabank_api.get_transactions(checking_id)).json()
    transaction_id = transactions[-1]["id"]

    response = await parabank_api.get_transaction(transaction_id)

    match response.status_code:
        case 200:
            assert response.json()["id"] == transaction_id
        case other:
            pytest.fail(f"Expected 200 fetching a real transaction, got {other}: {response.text[:300]}")


async def test_get_transaction_with_unknown_id_is_rejected(parabank_api):
    response = await parabank_api.get_transaction(999999999)

    match response.status_code:
        case 400:
            assert "Could not find transaction" in response.text
        case 200:
            pytest.fail(f"Expected unknown transaction lookup to be rejected, but got 200: {response.text[:300]}")
        case other:
            pytest.fail(f"Unexpected status code {other} for unknown transaction lookup: {response.text[:300]}")


async def test_find_transactions_by_amount(parabank_api, customer_with_two_accounts):
    checking_id = customer_with_two_accounts["checking_id"]
    savings_id = customer_with_two_accounts["savings_id"]
    await parabank_api.transfer_funds(checking_id, savings_id, 77)

    response = await parabank_api.get_transactions_by_amount(checking_id, 77)

    match response.status_code:
        case 200:
            matches = response.json()
            assert len(matches) >= 1
            assert all(t["amount"] == 77 for t in matches)
        case other:
            pytest.fail(f"Expected 200 finding transactions by amount, got {other}: {response.text[:300]}")


async def test_find_transactions_on_todays_date(parabank_api, customer_with_two_accounts):
    checking_id = customer_with_two_accounts["checking_id"]
    savings_id = customer_with_two_accounts["savings_id"]
    await parabank_api.transfer_funds(checking_id, savings_id, 15)
    today = datetime.now().strftime("%m-%d-%Y")

    response = await parabank_api.get_transactions_on_date(checking_id, today)

    match response.status_code:
        case 200:
            assert len(response.json()) >= 1
        case other:
            pytest.fail(f"Expected 200 finding transactions on today's date, got {other}: {response.text[:300]}")


async def test_find_transactions_in_a_date_range(parabank_api, customer_with_two_accounts):
    checking_id = customer_with_two_accounts["checking_id"]
    savings_id = customer_with_two_accounts["savings_id"]
    await parabank_api.transfer_funds(checking_id, savings_id, 33)
    today = datetime.now().strftime("%m-%d-%Y")

    response = await parabank_api.get_transactions_by_date_range(checking_id, today, today)

    match response.status_code:
        case 200:
            transactions = response.json()
            assert len(transactions) >= 1
            assert any(t["amount"] == 33 for t in transactions)
        case other:
            pytest.fail(f"Expected 200 finding transactions in a date range, got {other}: {response.text[:300]}")


async def test_find_transactions_by_month_and_type(parabank_api, customer_with_two_accounts):
    checking_id = customer_with_two_accounts["checking_id"]
    savings_id = customer_with_two_accounts["savings_id"]
    await parabank_api.transfer_funds(checking_id, savings_id, 20)
    month = datetime.now().strftime("%B")

    response = await parabank_api.get_transactions_by_month_and_type(checking_id, month, "Debit")

    match response.status_code:
        case 200:
            debits = response.json()
            assert len(debits) >= 1
            assert all(t["type"] == "Debit" for t in debits)
        case other:
            pytest.fail(f"Expected 200 finding transactions by month/type, got {other}: {response.text[:300]}")
