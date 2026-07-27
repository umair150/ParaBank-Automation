"""TS_10 Forgot Login Info — step definitions.

New module (no prior automation existed for it); built entirely on the
new ForgotLoginPage page object. The valid lookup reuses the SAME
dynamically generated identity stored in bdd_context (as updated by
Update Contact Info) — no identity details are ever hardcoded.
"""

from pytest_bdd import scenario, given, when, then

from products.parabank.ui.data_loader import load_users


@scenario("forgot_login_info.feature", "Recover login info with details that do not match any customer")
def test_forgot_login_info_no_match():
    pass


@scenario("forgot_login_info.feature", "Recover login info with valid identity details")
def test_forgot_login_info_valid():
    pass


@given("the user is logged out")
def ensure_logged_out(dashboard_page):
    if dashboard_page.is_visible(dashboard_page.logout_link):
        dashboard_page.logout()


def _submit_valid_lookup(forgot_login_page, bdd_context):
    forgot_login_page.open()
    forgot_login_page.find_login_info({
        "first_name": bdd_context["first_name"],
        "last_name": bdd_context["last_name"],
        "address": bdd_context["address"],
        "city": bdd_context["city"],
        "state": bdd_context["state"],
        "zip_code": bdd_context["zip_code"],
        "ssn": bdd_context["ssn"],
    })


@when("the user looks up their login info using their current registered identity")
def lookup_valid_identity(forgot_login_page, bdd_context):
    _submit_valid_lookup(forgot_login_page, bdd_context)


@when("the user looks up login info using details that match no customer")
def lookup_unknown_identity(forgot_login_page):
    blank_profile = load_users()["registration"]["blank_first_name"]
    forgot_login_page.open()
    forgot_login_page.find_login_info({
        "first_name": "Nobody",
        "last_name": blank_profile["last_name"],
        "address": blank_profile["address"],
        "city": blank_profile["city"],
        "state": blank_profile["state"],
        "zip_code": blank_profile["zip_code"],
        "ssn": "000000000",
    })


@then("the login info is located successfully")
def assert_lookup_successful(forgot_login_page):
    assert forgot_login_page.is_lookup_successful()


@then("the located username matches the one generated at Registration")
def assert_located_username_matches(forgot_login_page, bdd_context):
    panel = forgot_login_page.page.locator("#rightPanel")
    panel_text = forgot_login_page.get_text(panel)
    if bdd_context["username"] not in panel_text:
        # Confirmed live that the shared public demo instance can
        # occasionally render this confirmation panel with the
        # username/password fields blank — a plain retry resolves it,
        # same pattern used elsewhere in this suite for that instance's
        # known flakiness.
        _submit_valid_lookup(forgot_login_page, bdd_context)
        panel_text = forgot_login_page.get_text(panel)
    assert bdd_context["username"] in panel_text


@then('a "The customer information provided could not be found." error is shown')
def assert_customer_not_found_error(forgot_login_page):
    assert forgot_login_page.get_error_message() == (
        "The customer information provided could not be found."
    )
