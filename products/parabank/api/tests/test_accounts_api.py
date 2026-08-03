import pytest


async def test_get_account_returns_the_right_account(parabank_api, customer_with_checking):
    response = await parabank_api.get_account(customer_with_checking["checking_id"])

    match response.status_code:
        case 200:
            account = response.json()
            assert account["id"] == customer_with_checking["checking_id"]
            assert account["customerId"] == customer_with_checking["id"]
            assert account["type"] == "CHECKING"
        case other:
            pytest.fail(f"Expected 200 fetching a real account, got {other}: {response.text[:300]}")


async def test_get_account_with_unknown_id_is_rejected(parabank_api):
    response = await parabank_api.get_account(999999999)

    match response.status_code:
        case 400:
            assert "Could not find account" in response.text
        case 200:
            pytest.fail(f"Expected unknown account lookup to be rejected, but got 200: {response.text[:300]}")
        case other:
            pytest.fail(f"Unexpected status code {other} for unknown account lookup: {response.text[:300]}")


async def test_get_customer_returns_the_right_customer(parabank_api, registered_customer):
    response = await parabank_api.get_customer(registered_customer["id"])

    match response.status_code:
        case 200:
            customer = response.json()
            assert customer["id"] == registered_customer["id"]
            assert customer["firstName"] == "Api"
            assert customer["lastName"] == "Test"
        case other:
            pytest.fail(f"Expected 200 fetching a real customer, got {other}: {response.text[:300]}")


async def test_get_customer_with_unknown_id_is_rejected(parabank_api):
    response = await parabank_api.get_customer(999999999)

    match response.status_code:
        case 400:
            assert "Could not find customer" in response.text
        case 200:
            pytest.fail(f"Expected unknown customer lookup to be rejected, but got 200: {response.text[:300]}")
        case other:
            pytest.fail(f"Unexpected status code {other} for unknown customer lookup: {response.text[:300]}")
