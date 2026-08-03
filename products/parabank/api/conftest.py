import time

import pytest_asyncio

from products.parabank.api.config import BASE_URL
from products.parabank.api.endpoints.parabank_api import ACCOUNT_TYPE_SAVINGS, ParaBankApi


@pytest_asyncio.fixture
async def parabank_api():
    api = ParaBankApi(BASE_URL)
    yield api
    await api.client.aclose()


@pytest_asyncio.fixture
async def registered_customer(parabank_api):
    """Registers a brand-new ParaBank customer via the same register.htm
    form the UI uses (see ParaBankApi.register_customer's docstring for
    why — there's no pure REST creation endpoint), entirely over HTTP
    with no browser involved. Returns the credentials plus the REST
    login response body (id, name, address, ...).
    """
    suffix = str(int(time.time() * 1000))[-9:]
    credentials = {"username": f"api_user_{suffix}", "password": "Test@1234"}

    await parabank_api.register_customer({
        "first_name": "Api",
        "last_name": "Test",
        "address": "123 Test Street",
        "city": "Testville",
        "state": "CA",
        "zip_code": "90210",
        "phone": "5551234567",
        "ssn": suffix,
        **credentials,
    })

    login_response = await parabank_api.login(credentials["username"], credentials["password"])
    assert login_response.status_code == 200, (
        f"Setup failed: could not log in freshly registered customer "
        f"'{credentials['username']}': {login_response.status_code} {login_response.text}"
    )

    return {**credentials, **login_response.json()}


@pytest_asyncio.fixture
async def customer_with_checking(parabank_api, registered_customer):
    """A registered customer plus the id of the CHECKING account
    ParaBank auto-opens at registration — the shared starting point
    for tests that need a real, funded source account (transfer,
    bill pay, withdraw, deposit, open-new-account).
    """
    response = await parabank_api.get_customer_accounts(registered_customer["id"])
    assert response.status_code == 200, (
        f"Setup failed: could not fetch accounts for customer "
        f"{registered_customer['id']}: {response.status_code} {response.text}"
    )
    accounts = response.json()
    checking_id = next(a["id"] for a in accounts if a["type"] == "CHECKING")
    return {**registered_customer, "checking_id": checking_id}


@pytest_asyncio.fixture
async def customer_with_two_accounts(parabank_api, customer_with_checking):
    """Adds a second (SAVINGS) account to customer_with_checking, via
    the real createAccount endpoint, for tests that need to move
    money between two accounts owned by the same customer (transfer,
    find-transactions).
    """
    response = await parabank_api.create_account(
        customer_with_checking["id"], ACCOUNT_TYPE_SAVINGS, customer_with_checking["checking_id"]
    )
    assert response.status_code == 200, f"Setup failed: could not open savings account: {response.text}"

    return {**customer_with_checking, "savings_id": response.json()["id"]}
