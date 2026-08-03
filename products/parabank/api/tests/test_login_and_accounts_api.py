import pytest


async def test_login_with_invalid_credentials_is_rejected(parabank_api):
    """Negative path: a well-formed but wrong username/password pair is
    rejected by the REST login endpoint, with no dependency on any
    pre-existing account.
    """
    response = await parabank_api.login("nonexistent_user_should_not_exist", "WrongPass1")

    match response.status_code:
        case 400:
            assert "Invalid username and/or password" in response.text
        case 200:
            pytest.fail(f"Expected invalid login to be rejected, but got 200: {response.text[:300]}")
        case other:
            pytest.fail(f"Unexpected status code {other} for invalid login: {response.text[:300]}")


async def test_register_then_login_returns_the_new_customer(registered_customer):
    """Register + REST login round trip: proves the API layer can both
    create and authenticate a customer end to end, with no browser
    involved.
    """
    assert registered_customer["firstName"] == "Api"
    assert registered_customer["lastName"] == "Test"
    assert registered_customer["id"] > 0


async def test_new_customer_has_a_starting_checking_account(parabank_api, registered_customer):
    """A freshly registered customer already has exactly one CHECKING
    account (ParaBank auto-opens one at registration, confirmed live).
    """
    response = await parabank_api.get_customer_accounts(registered_customer["id"])

    match response.status_code:
        case 200:
            accounts = response.json()
            assert len(accounts) == 1
            assert accounts[0]["type"] == "CHECKING"
            assert accounts[0]["customerId"] == registered_customer["id"]
        case other:
            pytest.fail(f"Expected 200 fetching new customer's accounts, got {other}: {response.text[:300]}")
