"""TS_01 Registration — step definitions.

Calls RegisterPage/DashboardPage methods only; no automation logic is
duplicated here. The valid scenario is the single source of the
dynamically generated username/password reused by every later feature
in the regression run, via the session-scoped `bdd_context` fixture
(see conftest.py).
"""

import time

from pytest_bdd import scenario, given, when, then

from framework.utils.helpers import random_username
from framework.utils.sync_bridge import async_step
from products.parabank.ui.data_loader import load_users


@scenario("registration.feature", "Register with all valid details")
def test_register_with_valid_details():
    pass


@scenario("registration.feature", "Register with a blank First Name")
def test_register_with_blank_first_name():
    pass


@given("the user is on the Registration page")
@async_step
async def open_registration_page(register_page):
    await register_page.open()


@when("the user registers a new account with a freshly generated username and password")
@async_step
async def register_valid_user(register_page, bdd_context):
    users = load_users()
    profile = users["registration"]["valid_profile"]
    ssn = str(int(time.time() * 1000))[-9:]
    credentials = {"username": random_username(), "password": users["default_password"]}

    bdd_context.update(credentials)
    bdd_context.update({**profile, "ssn": ssn})

    await register_page.register({
        **profile,
        "ssn": ssn,
        "username": credentials["username"],
        "password": credentials["password"],
        "confirm_password": credentials["password"],
    })


@when("the user submits the registration form with the First Name left blank")
@async_step
async def register_blank_first_name(register_page):
    users = load_users()
    data = users["registration"]["blank_first_name"]
    password = users["default_password"]

    await register_page.register({
        **data,
        "username": random_username(),
        "password": password,
        "confirm_password": password,
    })


@when("the generated credentials are stored for reuse in later scenarios")
@async_step
async def confirm_credentials_stored(bdd_context):
    assert bdd_context.get("username") and bdd_context.get("password"), (
        "Expected the freshly generated username/password to already be "
        "stored in bdd_context by the previous step"
    )


@then("a new account is created and the user is redirected to Accounts Overview")
@async_step
async def assert_registration_succeeded(dashboard_page):
    assert await dashboard_page.is_loaded(), (
        "Expected to land on Accounts Overview after successful registration"
    )


@then('the "Welcome" heading is displayed for the new account')
@async_step
async def assert_welcome_heading(dashboard_page):
    assert "Welcome" in await dashboard_page.get_heading_text()


@then("the user logs out to hand off an anonymous session to the Login scenarios")
@async_step
async def logout_after_registration(dashboard_page, login_page):
    await dashboard_page.logout()
    await login_page.username_input.wait_for(state="visible")


@then("the registration is rejected")
@async_step
async def assert_registration_rejected(register_page):
    assert "register.htm" in register_page.current_url, (
        "Expected to remain on the Register page when First Name is blank"
    )


@then("the user remains on the Registration page")
@async_step
async def assert_still_on_registration_page(register_page):
    assert "register.htm" in register_page.current_url
