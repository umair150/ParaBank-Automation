import pytest

from framework.utils.retry import retry_once


@pytest.mark.smoke
@pytest.mark.sanity
@pytest.mark.regression
async def test_login_with_valid_credentials(page, login_page, registered_user, dashboard_page):
    """TC-025: Login with valid credentials (happy path).

    Retries the whole login submission once: the shared public demo
    backend occasionally rejects a login attempted immediately after
    registration ("could not be verified") — read-after-write lag on
    the new customer record, the same documented flakiness as
    utils/retry.py and DashboardPage.get_account_numbers(). is_loaded()
    raises a Playwright TimeoutError (not a plain assert-False) when
    that happens, which is exactly what retry_once catches.
    """
    async def _login_and_verify():
        await login_page.open()
        await login_page.login(registered_user["username"], registered_user["password"])
        assert await dashboard_page.is_loaded(), (
            "Expected to land on Accounts Overview after a valid login"
        )

    await retry_once(_login_and_verify)


@pytest.mark.regression
@pytest.mark.xfail(
    reason="BUG: TC-026 -- login succeeds with an incorrect password for a "
    "valid username instead of being rejected. Confirmed not a test-setup "
    "issue (logout verified before this test runs). Logged in test case "
    "workbook, Login module, TC-026.",
    strict=True,
)
async def test_login_with_incorrect_password(page, login_page, registered_user):
    """TC-026: Login with incorrect password.

    Expected: Login is rejected with an error message; user is NOT
    redirected to Accounts Overview.
    """
    await login_page.open()
    await login_page.login(registered_user["username"], "WrongPass1")

    assert "overview.htm" not in login_page.current_url, (
        "Login should be rejected with a wrong password"
    )
    assert await login_page.get_error_message() != "", (
        "Expected an error message to be shown for invalid credentials"
    )
