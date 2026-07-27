"""TS_04 Accounts Overview — step definitions.

New module (no prior automation existed for it); built entirely on the
existing DashboardPage methods.
"""

from pytest_bdd import scenario, when, then


@scenario("accounts_overview.feature", "Accounts Overview lists every account opened so far")
def test_accounts_overview_lists_all_accounts():
    pass


@when("the user views Accounts Overview", target_fixture="account_numbers")
def view_accounts_overview(dashboard_page):
    return dashboard_page.get_account_numbers()


@then("the Checking and Savings account numbers from earlier scenarios are both listed")
def assert_known_accounts_listed(account_numbers, bdd_context):
    assert bdd_context["checking_account_id"] in account_numbers
    assert bdd_context["savings_account_id"] in account_numbers


@then("the Accounts Overview page is confirmed loaded")
def assert_overview_loaded(dashboard_page):
    assert dashboard_page.is_loaded()
