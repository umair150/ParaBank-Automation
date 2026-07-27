import time

import pytest

from products.parabank.api.config import BASE_URL
from products.parabank.api.endpoints.parabank_api import ParaBankApi


@pytest.fixture
def parabank_api():
    return ParaBankApi(BASE_URL)


@pytest.fixture
def registered_customer(parabank_api):
    """Registers a brand-new ParaBank customer via the same register.htm
    form the UI uses (see ParaBankApi.register_customer's docstring for
    why — there's no pure REST creation endpoint), entirely over HTTP
    with no browser involved. Returns the credentials plus the REST
    login response body (id, name, address, ...).
    """
    suffix = str(int(time.time() * 1000))[-9:]
    credentials = {"username": f"api_user_{suffix}", "password": "Test@1234"}

    parabank_api.register_customer({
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

    login_response = parabank_api.login(credentials["username"], credentials["password"])
    assert login_response.status_code == 200, (
        f"Setup failed: could not log in freshly registered customer "
        f"'{credentials['username']}': {login_response.status_code} {login_response.text}"
    )

    return {**credentials, **login_response.json()}
