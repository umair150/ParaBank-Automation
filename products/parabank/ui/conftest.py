"""ParaBank-specific fixtures and reporting metadata.

Root conftest.py (see its docstring) provides the generic Playwright
driver fixtures and pytest-html/BDD-dashboard hooks; everything here is
ParaBank-only: page-object fixtures, the shared BDD regression-flow
state, user-journey fixtures, and the per-module run order/Feature
descriptions this product registers into
framework.reporting.feature_registry so the generic dashboard hooks
can render them without any framework code knowing ParaBank exists.
"""

import time
from pathlib import Path

import pytest
import pytest_asyncio
from pytest_bdd import given

from framework.reporting.feature_registry import (
    register_dashboard_context,
    register_feature_info,
    register_report_title,
    register_run_order,
)
from framework.utils.helpers import random_username
from framework.utils.sync_bridge import async_step
from products.parabank.ui.config import BASE_URL, HEADLESS
from products.parabank.ui.pages.bill_pay_page import BillPayPage
from products.parabank.ui.pages.contact_page import ContactPage
from products.parabank.ui.pages.dashboard_page import DashboardPage
from products.parabank.ui.pages.find_transactions_page import FindTransactionsPage
from products.parabank.ui.pages.forgot_login_page import ForgotLoginPage
from products.parabank.ui.pages.login_page import LoginPage
from products.parabank.ui.pages.open_new_account_page import OpenNewAccountPage
from products.parabank.ui.pages.register_page import RegisterPage
from products.parabank.ui.pages.request_loan_page import RequestLoanPage
from products.parabank.ui.pages.transfer_page import TransferPage
from products.parabank.ui.pages.update_contact_page import UpdateContactPage

# -----------------------
# Page Object Fixtures
# -----------------------

@pytest.fixture
def login_page(page):
    return LoginPage(page)


@pytest.fixture
def register_page(page):
    return RegisterPage(page)


@pytest.fixture
def dashboard_page(page):
    return DashboardPage(page)


@pytest.fixture
def open_new_account_page(page):
    return OpenNewAccountPage(page)


@pytest.fixture
def transfer_page(page):
    return TransferPage(page)


@pytest.fixture
def find_transactions_page(page):
    return FindTransactionsPage(page)


@pytest.fixture
def bill_pay_page(page):
    return BillPayPage(page)


@pytest.fixture
def update_contact_page(page):
    return UpdateContactPage(page)


@pytest.fixture
def request_loan_page(page):
    return RequestLoanPage(page)


@pytest.fixture
def forgot_login_page(page):
    return ForgotLoginPage(page)


@pytest.fixture
def contact_page(page):
    return ContactPage(page)


# -----------------------
# BDD regression flow: shared session state
# -----------------------
#
# The Registration → Login → ... → Customer Care feature files (see
# features/, step_defs/) all run against the ONE shared browser/
# context/page (from the root conftest's driver_factory fixtures) and
# are meant to reuse the SAME dynamically generated user end-to-end,
# rather than each registering its own fresh account the way the
# fixtures below do. `bdd_context` is that hand-off point:
# Registration's steps populate it (credentials, profile fields) and
# every later feature's steps read/update it — e.g. Open New Account
# stores the savings account id it creates, Update Contact Info
# overwrites the address fields once they change on the live customer
# record, etc.
@pytest.fixture(scope="session")
def bdd_context():
    return {}


@given("the user is logged in")
@async_step
async def bdd_user_is_logged_in(dashboard_page, bdd_context):
    """Shared by every feature file after Login — the browser/context/
    page are session-scoped, so this is a sanity check that the prior
    scenario's login is still in effect, not a fresh login."""
    assert bdd_context.get("username"), (
        "Expected credentials to already be stored by the Registration "
        "scenario before this step runs"
    )
    assert await dashboard_page.is_loaded()


async def _ensure_logged_out(page):
    """Registration-dependent fixtures need an anonymous session to see
    the register form at all — with a single page/context reused for
    the whole run (see the root conftest's `page` fixture), a prior
    test that deliberately stayed logged in (e.g. `logged_in_user`)
    would otherwise leave the shared page authenticated here, and
    ParaBank redirects an already-logged-in session away from
    register.htm instead of rendering it — which surfaces as a
    confusing timeout waiting for the first form field, not an obvious
    auth error.
    """
    logout_link = page.get_by_role("link", name="Log Out")
    if await logout_link.is_visible():
        await logout_link.click()
        await page.locator("input[name='username']").wait_for(state="visible")


@pytest_asyncio.fixture
async def registered_user(register_page, dashboard_page, login_page):
    """Registers a brand-new ParaBank account and logs it back out.

    Returns the credentials dict so tests that need a *known valid,
    already-existing* account (e.g. Login test cases) don't have to
    duplicate registration logic. Username/SSN are suffixed with a
    millisecond timestamp so parallel/repeat runs never collide —
    that collision is instead tested deliberately by TC-013.
    """
    suffix = str(int(time.time() * 1000))[-9:]

    credentials = {
        "username": random_username(),
        "password": "Test@1234",
    }

    await _ensure_logged_out(register_page.page)
    await register_page.open()
    await register_page.register({
        "first_name": "Umair",
        "last_name": "Khan",
        "address": "123 Test Street",
        "city": "Lahore",
        "state": "Punjab",
        "zip_code": "54000",
        "phone": "03001234567",
        "ssn": suffix,
        "username": credentials["username"],
        "password": credentials["password"],
        "confirm_password": credentials["password"],
    })

    await dashboard_page.is_loaded()
    await dashboard_page.logout()

    # Sanity check: confirm logout actually landed us back on a login
    # form, not just "some other page". If this ever fails, it means
    # a later test's unexpected pass (e.g. wrong-password login still
    # succeeding) is caused by a stale session here — not a genuine
    # ParaBank bug — so we'd know exactly where to look.
    await login_page.username_input.wait_for(state="visible")

    return credentials


@pytest_asyncio.fixture
async def logged_in_user(register_page, dashboard_page):
    """Registers a brand-new user and stays logged in (unlike
    `registered_user`, which logs back out).

    For flows that only need *a* logged-in account, not specifically
    2+ accounts — confirmed live that Bill Pay works fine with a
    single account (it auto-selects the sole account as "From",
    same behavior as Transfer's from-account default).
    """
    suffix = str(int(time.time() * 1000))[-9:]

    credentials = {
        "username": random_username(),
        "password": "Test@1234",
    }

    await _ensure_logged_out(register_page.page)
    await register_page.open()
    await register_page.register({
        "first_name": "Umair",
        "last_name": "Khan",
        "address": "123 Test Street",
        "city": "Lahore",
        "state": "Punjab",
        "zip_code": "54000",
        "phone": "03001234567",
        "ssn": suffix,
        "username": credentials["username"],
        "password": credentials["password"],
        "confirm_password": credentials["password"],
    })

    await dashboard_page.is_loaded()

    return credentials


@pytest_asyncio.fixture
async def funded_user_two_accounts(register_page, dashboard_page, open_new_account_page):
    """Registers a brand-new user (stays logged in — unlike
    `registered_user`, which logs back out) and opens a second
    (Savings) account, since Transfer Funds and Find Transactions (via
    funded_user_with_known_transaction) need 2+ accounts to exist. Bill
    Pay does NOT need this — see `logged_in_user` — a single account is
    enough since ParaBank auto-selects it as the default "From" account.

    Deliberately does NOT scrape the checking account's number off
    the Accounts Overview table — that selector isn't reliable yet.
    Instead this relies on ParaBank's confirmed default behavior
    (verified via Playwright codegen): it auto-selects your only
    existing account as the funding source unless told otherwise, so
    tests only need the new Savings account's number as an explicit
    "to" target.
    """
    suffix = str(int(time.time() * 1000))[-9:]

    credentials = {
        "username": random_username(),
        "password": "Test@1234",
    }

    await _ensure_logged_out(register_page.page)
    await register_page.open()
    await register_page.register({
        "first_name": "Umair",
        "last_name": "Khan",
        "address": "123 Test Street",
        "city": "Lahore",
        "state": "Punjab",
        "zip_code": "54000",
        "phone": "03001234567",
        "ssn": suffix,
        "username": credentials["username"],
        "password": credentials["password"],
        "confirm_password": credentials["password"],
    })

    await dashboard_page.is_loaded()

    await open_new_account_page.open()
    savings_account_id = await open_new_account_page.open_new_account(account_type="SAVINGS")

    return {
        **credentials,
        "savings_account_id": savings_account_id,
    }


@pytest_asyncio.fixture
async def funded_user_with_known_transaction(funded_user_two_accounts, dashboard_page):
    """Extends funded_user_two_accounts with the checking account's ID.

    funded_user_two_accounts deliberately avoids scraping it (see that
    fixture's docstring — the #accountTable selector wasn't reliable
    enough to depend on for Transfer/Bill Pay, which don't need it).
    Find Transactions tests do need it, to target the one known
    transaction that opening the second account is guaranteed to
    produce: a $100.00 "Funds Transfer Sent" debit on checking, dated
    today (confirmed via the live services_proxy/bank/accounts/{id}/
    transactions endpoint). dashboard_page.get_account_numbers()
    already has a reload-and-retry built in for this table, so the
    risk called out in that docstring is bounded here.
    """
    account_numbers = await dashboard_page.get_account_numbers()
    checking_account_id = next(
        acc for acc in account_numbers
        if acc != funded_user_two_accounts["savings_account_id"]
    )

    return {
        **funded_user_two_accounts,
        "checking_account_id": checking_account_id,
    }


# -----------------------
# Fixed Run Order
# -----------------------

# Mirrors the real user journey rather than the default alphabetical
# file order pytest would otherwise use (bill_pay, find_transactions,
# login, open_new_account, registration, transfer). Files not listed
# here (if any get added later) run after these, in whatever order
# pytest collected them.
MODULE_RUN_ORDER = [
    "test_registration.py",
    "test_login.py",
    "test_open_new_account.py",
    "test_transfer.py",
    "test_bill_pay.py",
    "test_find_transactions.py",
    # BDD regression flow (step_defs/) — Registration through Customer
    # Care, sharing one dynamically generated user/session end-to-end.
    "test_registration_steps.py",
    "test_login_steps.py",
    "test_open_new_account_steps.py",
    "test_accounts_overview_steps.py",
    "test_fund_transfer_steps.py",
    "test_bill_pay_steps.py",
    "test_find_transactions_steps.py",
    "test_update_contact_info_steps.py",
    "test_request_loan_steps.py",
    "test_forgot_login_info_steps.py",
    "test_customer_care_steps.py",
]
register_run_order(MODULE_RUN_ORDER)


# -----------------------
# Feature-wise summary: maps each test file to a Feature (module) name
# + description, for the HTML report's summary section.
# -----------------------

FEATURES_DIR = Path(__file__).resolve().parent / "features"

# tests/*.py has no .feature file to read a description from, so its
# Feature descriptions are written out by hand here.
LEGACY_MODULE_INFO = {
    "test_registration.py": ("Registration", "Register a new ParaBank account with valid and invalid details."),
    "test_login.py": ("Login", "Log in to an existing account with valid and invalid credentials."),
    "test_open_new_account.py": ("Open New Account", "Open new Checking/Savings accounts under an existing profile."),
    "test_transfer.py": ("Fund Transfer", "Transfer funds between the user's own accounts."),
    "test_bill_pay.py": ("Bill Pay", "Pay bills from the Checking account to external payees."),
    "test_find_transactions.py": ("Find Transactions", "Search transaction history by amount, transaction ID, date, or date range."),
}

# step_defs/*.py each map 1:1 to a features/*.feature file, whose
# description is read directly off the Feature's own user-story lines
# below, so it can't drift out of sync with the .feature file itself.
BDD_STEP_FILE_TO_FEATURE = {
    "test_registration_steps.py": "registration.feature",
    "test_login_steps.py": "login.feature",
    "test_open_new_account_steps.py": "open_new_account.feature",
    "test_accounts_overview_steps.py": "accounts_overview.feature",
    "test_fund_transfer_steps.py": "fund_transfer.feature",
    "test_bill_pay_steps.py": "bill_pay.feature",
    "test_find_transactions_steps.py": "find_transactions.feature",
    "test_update_contact_info_steps.py": "update_contact_info.feature",
    "test_request_loan_steps.py": "request_loan.feature",
    "test_forgot_login_info_steps.py": "forgot_login_info.feature",
    "test_customer_care_steps.py": "customer_care.feature",
}


def _parse_feature_header(feature_filename):
    """Every features/*.feature file in this suite follows the same
    'Feature: <name>' + 'As a / I want / So that' user-story shape
    right underneath it — reading exactly those lines back out gives a
    one-line description without duplicating it by hand.
    """
    lines = (FEATURES_DIR / feature_filename).read_text(encoding="utf-8").splitlines()
    name = lines[0].split("Feature:", 1)[1].strip()
    story_lines = [line.strip() for line in lines[1:4] if line.strip()]
    return name, " ".join(story_lines)


register_feature_info({
    **LEGACY_MODULE_INFO,
    **{
        step_file: _parse_feature_header(feature_file)
        for step_file, feature_file in BDD_STEP_FILE_TO_FEATURE.items()
    },
})
register_report_title("ParaBank Automation — Test Dashboard")
register_dashboard_context(BASE_URL, HEADLESS)
