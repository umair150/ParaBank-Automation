import base64
import html
import os
import re
import time
from collections import defaultdict
from pathlib import Path

import pytest
import pytest_html
from playwright.sync_api import sync_playwright
from pytest_bdd import given

from pages.login_page import LoginPage
from pages.register_page import RegisterPage
from pages.dashboard_page import DashboardPage
from pages.open_new_account_page import OpenNewAccountPage
from pages.transfer_page import TransferPage
from pages.find_transactions_page import FindTransactionsPage
from pages.bill_pay_page import BillPayPage
from pages.update_contact_page import UpdateContactPage
from pages.request_loan_page import RequestLoanPage
from pages.forgot_login_page import ForgotLoginPage
from pages.contact_page import ContactPage
from config.config import HEADLESS
from utils.helpers import random_username
from utils.reporter import get_steps, clear_steps
from utils import bdd_dashboard


# -----------------------
# Playwright Fixtures
# -----------------------

@pytest.fixture(scope="session")
def playwright_instance():
    with sync_playwright() as p:
        yield p


@pytest.fixture(scope="session")
def browser(playwright_instance):
    """One browser process for the whole test session — launched once,
    not per test, so a headed run doesn't pop open a new window for
    every test case.
    """
    browser = playwright_instance.chromium.launch(headless=HEADLESS)
    yield browser
    browser.close()


@pytest.fixture(scope="session")
def context(browser):
    """One browser context for the whole session, reused by every test."""
    context = browser.new_context()
    yield context
    context.close()


@pytest.fixture(scope="session")
def page(context):
    """One page for the whole session, reused by every test."""
    page = context.new_page()
    yield page


@pytest.fixture(autouse=True)
def _reset_steps():
    """Clears the step log before each test so the HTML report shows
    only the steps that ran during that specific test."""
    clear_steps()
    yield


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
# context/page above and are meant to reuse the SAME dynamically
# generated user end-to-end, rather than each registering its own
# fresh account the way the fixtures below do. `bdd_context` is that
# hand-off point: Registration's steps populate it (credentials,
# profile fields) and every later feature's steps read/update it —
# e.g. Open New Account stores the savings account id it creates,
# Update Contact Info overwrites the address fields once they change
# on the live customer record, etc.
@pytest.fixture(scope="session")
def bdd_context():
    return {}


# -----------------------
# BDD dashboard (reports/bdd_report.html) — see utils/bdd_dashboard.py.
# pytest-bdd hands these hooks fully-resolved Feature/Scenario/Step
# objects (real step text, tags), which the dashboard groups by
# module/scenario independently of pytest-html's results table.
# -----------------------

def pytest_bdd_before_scenario(request, feature, scenario):
    bdd_dashboard.record_scenario_start(request, feature, scenario)


def pytest_bdd_step_error(request, feature, scenario, step, step_func, step_func_args, exception):
    bdd_dashboard.record_step_error(request, step, exception)


@given("the user is logged in")
def bdd_user_is_logged_in(dashboard_page, bdd_context):
    """Shared by every feature file after Login — the browser/context/
    page are session-scoped, so this is a sanity check that the prior
    scenario's login is still in effect, not a fresh login."""
    assert bdd_context.get("username"), (
        "Expected credentials to already be stored by the Registration "
        "scenario before this step runs"
    )
    assert dashboard_page.is_loaded()


def _ensure_logged_out(page):
    """Registration-dependent fixtures need an anonymous session to see
    the register form at all — with a single page/context reused for
    the whole run (see conftest.py's `page` fixture), a prior test that
    deliberately stayed logged in (e.g. `logged_in_user`) would
    otherwise leave the shared page authenticated here, and ParaBank
    redirects an already-logged-in session away from register.htm
    instead of rendering it — which surfaces as a confusing timeout
    waiting for the first form field, not an obvious auth error.
    """
    logout_link = page.get_by_role("link", name="Log Out")
    if logout_link.is_visible():
        logout_link.click()
        page.locator("input[name='username']").wait_for(state="visible")


@pytest.fixture
def registered_user(register_page, dashboard_page, login_page):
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

    _ensure_logged_out(register_page.page)
    register_page.open()
    register_page.register({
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

    dashboard_page.is_loaded()
    dashboard_page.logout()

    # Sanity check: confirm logout actually landed us back on a login
    # form, not just "some other page". If this ever fails, it means
    # a later test's unexpected pass (e.g. wrong-password login still
    # succeeding) is caused by a stale session here — not a genuine
    # ParaBank bug — so we'd know exactly where to look.
    login_page.username_input.wait_for(state="visible")

    return credentials


@pytest.fixture
def logged_in_user(register_page, dashboard_page):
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

    _ensure_logged_out(register_page.page)
    register_page.open()
    register_page.register({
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

    dashboard_page.is_loaded()

    return credentials


@pytest.fixture
def funded_user_two_accounts(register_page, dashboard_page, open_new_account_page):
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

    _ensure_logged_out(register_page.page)
    register_page.open()
    register_page.register({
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

    dashboard_page.is_loaded()

    open_new_account_page.open()
    savings_account_id = open_new_account_page.open_new_account(account_type="SAVINGS")

    return {
        **credentials,
        "savings_account_id": savings_account_id,
    }


@pytest.fixture
def funded_user_with_known_transaction(funded_user_two_accounts, dashboard_page):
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
    account_numbers = dashboard_page.get_account_numbers()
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


def pytest_collection_modifyitems(items):
    def sort_key(item):
        filename = item.fspath.basename
        try:
            return MODULE_RUN_ORDER.index(filename)
        except ValueError:
            return len(MODULE_RUN_ORDER)

    items.sort(key=sort_key)


# -----------------------
# Feature-wise summary: maps each test file to a Feature (module) name
# + description, for the HTML report's summary section below.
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


def _feature_display_info(item):
    filename = item.fspath.basename
    if filename in LEGACY_MODULE_INFO:
        return LEGACY_MODULE_INFO[filename]
    if filename in BDD_STEP_FILE_TO_FEATURE:
        return _parse_feature_header(BDD_STEP_FILE_TO_FEATURE[filename])
    return (filename, "")


_feature_stats = defaultdict(lambda: {"passed": 0, "failed": 0, "xfailed": 0})
_feature_descriptions = {}

# The three test-type markers declared in pytest.ini. A test can carry
# more than one at once (e.g. TC-025 is smoke+sanity+regression), so
# the Filter by Type dropdown below is membership-based, not exclusive
# — matching how @smoke/@sanity/@regression Gherkin tags already
# convert straight into these same pytest marks for the BDD suite.
TEST_TYPE_MARKERS = ("smoke", "sanity", "regression")
TEST_TYPE_ACCENTS = {"smoke": "#16a34a", "regression": "#2563eb", "sanity": "#f59e0b"}
_observed_test_types = set()
_type_stats = defaultdict(lambda: {"passed": 0, "failed": 0, "xfailed": 0})


# -----------------------
# HTML Report: steps, bug info, screenshot-on-failure
# -----------------------

@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):

    outcome = yield
    report = outcome.get_result()

    if report.when != "call":
        return

    bdd_dashboard.finalize_scenario(item, report)

    feature_name, feature_description = _feature_display_info(item)
    _feature_descriptions[feature_name] = feature_description
    if getattr(report, "wasxfail", None) is not None:
        _feature_stats[feature_name]["xfailed"] += 1
    elif report.passed:
        _feature_stats[feature_name]["passed"] += 1
    elif report.failed:
        _feature_stats[feature_name]["failed"] += 1

    extra = getattr(report, "extra", [])

    docstring = (item.obj.__doc__ or "").strip()
    if docstring:
        extra.append(pytest_html.extras.html(
            f'<div class="report-block description"><h4>Description</h4>{html.escape(docstring)}</div>'
        ))

    steps = get_steps()
    if steps:
        steps_html = "".join(f"<li>{html.escape(step)}</li>" for step in steps)
        extra.append(pytest_html.extras.html(
            f'<div class="report-block steps"><h4>Steps</h4><ol>{steps_html}</ol></div>'
        ))

    xfail_marker = item.get_closest_marker("xfail")
    bug_reason = xfail_marker.kwargs.get("reason") if xfail_marker else None
    if bug_reason:
        extra.append(pytest_html.extras.html(
            f'<div class="report-block bug"><h4>Bug</h4>{html.escape(bug_reason)}</div>'
        ))
    test_types = sorted({
        marker.name for marker in item.iter_markers()
        if marker.name in TEST_TYPE_MARKERS
    })
    _observed_test_types.update(test_types)
    for test_type in test_types:
        if getattr(report, "wasxfail", None) is not None:
            _type_stats[test_type]["xfailed"] += 1
        elif report.passed:
            _type_stats[test_type]["passed"] += 1
        elif report.failed:
            _type_stats[test_type]["failed"] += 1

    # Stashed for pytest_html_results_table_row below, which only
    # receives `report`, not `item` — so the marker lookup can't
    # happen there directly.
    report.bug_reason = bug_reason
    report.feature_name = feature_name
    report.test_types = test_types

    if report.failed:
        page = item.funcargs.get("page")
        if page:
            os.makedirs("screenshots", exist_ok=True)
            image_bytes = page.screenshot(path=f"screenshots/{item.name}.png")
            image_b64 = base64.b64encode(image_bytes).decode("ascii")
            extra.append(pytest_html.extras.image(image_b64, name="Screenshot"))

    report.extra = extra


def pytest_html_report_title(report):
    report.title = "ParaBank Automation — Test Dashboard"


# The (Un)check-the-boxes counts in pytest-html's summary ("7 Failed,
#26 Passed, ...") are rendered server-side once, from ALL collected
# results — pytest-html's own client-side filtering only ever hides/
# shows table rows, it never touches that text. So selecting a
# Feature from our dropdown filtered the rows but left those counts
# showing totals across every feature. This recomputes them from the
# same JSON blob pytest-html's own JS reads (#data-container), scoped
# to whichever feature is currently selected. CATEGORY_LABELS must
# stay in sync with the `_outcomes` labels in pytest_html/report_data.py.
_FEATURE_FILTER_SCRIPT = """
(function () {
  var currentFeature = '';
  var CATEGORY_LABELS = {
    failed: 'Failed',
    passed: 'Passed',
    skipped: 'Skipped',
    xfailed: 'Expected failures',
    xpassed: 'Unexpected passes',
    error: 'Errors',
    rerun: 'Reruns',
    retried: 'Retried'
  };

  var currentType = '';

  function cellText(cells, className) {
    for (var i = 0; i < (cells || []).length; i++) {
      if (cells[i].indexOf(className) !== -1) {
        var tmp = document.createElement('div');
        tmp.innerHTML = cells[i];
        return (tmp.textContent || '').trim();
      }
    }
    return '';
  }

  function getFeatureFromRow(cells) {
    return cellText(cells, 'col-feature');
  }

  function getTypesFromRow(cells) {
    for (var i = 0; i < (cells || []).length; i++) {
      if (cells[i].indexOf('col-type') !== -1) {
        var tmp = document.createElement('div');
        tmp.innerHTML = cells[i];
        var el = tmp.querySelector('.col-type');
        var raw = el ? el.getAttribute('data-types') : '';
        return raw ? raw.split(',').filter(Boolean) : [];
      }
    }
    return [];
  }

  function applyFilters() {
    document.querySelectorAll('#results-table tbody.results-table-row').forEach(function (tbody) {
      var featureCell = tbody.querySelector('.col-feature');
      var feature = featureCell ? featureCell.textContent.trim() : '';
      var featureOk = currentFeature === '' || feature === currentFeature;

      var typeCell = tbody.querySelector('.col-type');
      var types = typeCell ? (typeCell.getAttribute('data-types') || '').split(',').filter(Boolean) : [];
      var typeOk = currentType === '' || types.indexOf(currentType) !== -1;

      if (featureOk && typeOk) {
        tbody.style.removeProperty('display');
      } else {
        tbody.style.display = 'none';
      }
    });
  }

  function updateSummaryCounts() {
    var container = document.getElementById('data-container');
    if (!container) return;
    var data;
    try {
      data = JSON.parse(container.dataset.jsonblob);
    } catch (e) {
      return;
    }

    var counts = {};
    Object.keys(CATEGORY_LABELS).forEach(function (key) { counts[key] = 0; });

    Object.values(data.tests || {}).flat().forEach(function (test) {
      var feature = getFeatureFromRow(test.resultsTableRow);
      if (currentFeature !== '' && feature !== currentFeature) return;
      var types = getTypesFromRow(test.resultsTableRow);
      if (currentType !== '' && types.indexOf(currentType) === -1) return;
      var key = (test.result || '').toLowerCase();
      if (key in counts) {
        counts[key] += 1;
      }
    });

    Object.keys(CATEGORY_LABELS).forEach(function (key) {
      var span = document.querySelector('.filters span.' + key);
      if (!span) return;
      span.textContent = counts[key] + ' ' + CATEGORY_LABELS[key];
    });
  }

  function setTypeFilter(type) {
    currentType = type;
    document.querySelectorAll('.type-tab').forEach(function (tab) {
      tab.classList.toggle('active', tab.getAttribute('data-type') === type);
    });
    applyFilters();
    updateSummaryCounts();
  }

  function setFeatureFilter(feature, scrollToTable) {
    currentFeature = feature;
    var featureSelect = document.getElementById('featureFilterSelect');
    if (featureSelect) {
      featureSelect.value = feature;
    }
    applyFilters();
    updateSummaryCounts();
    if (scrollToTable) {
      var table = document.getElementById('results-table');
      if (table) {
        table.scrollIntoView({ behavior: 'smooth', block: 'start' });
      }
    }
  }

  document.addEventListener('DOMContentLoaded', function () {
    var featureSelect = document.getElementById('featureFilterSelect');
    if (featureSelect) {
      featureSelect.addEventListener('change', function () {
        setFeatureFilter(featureSelect.value, false);
      });
    }

    document.querySelectorAll('.type-tab, .type-card').forEach(function (el) {
      el.addEventListener('click', function () {
        setTypeFilter(el.getAttribute('data-type') || '');
      });
    });

    document.querySelectorAll('.feature-row-link').forEach(function (row) {
      row.addEventListener('click', function () {
        setFeatureFilter(row.getAttribute('data-feature') || '', true);
      });
    });

    var table = document.getElementById('results-table');
    if (table) {
      new MutationObserver(applyFilters).observe(table, { childList: true, subtree: true });
    }

    // Normalize the server-rendered ", "-suffixed counts into our own
    // formatting immediately, even before any filter is touched.
    applyFilters();
    updateSummaryCounts();
  });
})();
"""


def _pytest_html_outcomes(session):
    """Reaches into pytest-html's own plugin instance for its `outcomes`
    dict (passed/failed/skipped/xfailed/xpassed/error/rerun/retried
    counts) — the exact same numbers the native (Un)check-the-boxes row
    is built from. Reusing it (rather than re-deriving our own overall
    tally) guarantees the dashboard cards below always agree with that
    row. Falls back to None if pytest-html's internals ever change
    shape, in which case the overview cards are just skipped.
    """
    try:
        from pytest_html.basereport import BaseReport
    except ImportError:
        return None
    for plugin in session.config.pluginmanager.get_plugins():
        if isinstance(plugin, BaseReport):
            return plugin._report.outcomes
    return None


# (key, display label, color) — order controls both stat-tile order and
# donut slice order. rerun/retried are deliberately excluded: they're
# retry bookkeeping, not final outcomes, and are ~always 0 here.
_OUTCOME_META = [
    ("passed", "Passed", "#16a34a"),
    ("failed", "Failed", "#dc2626"),
    ("skipped", "Skipped", "#f59e0b"),
    ("xfailed", "XFailed", "#7c3aed"),
    ("xpassed", "XPassed", "#ea580c"),
    ("error", "Errors", "#991b1b"),
]


def _build_overview_block(session):
    outcomes = _pytest_html_outcomes(session)
    if not outcomes:
        return ""

    counts = {key: outcomes.get(key, {}).get("value", 0) for key, _, _ in _OUTCOME_META}
    total = sum(counts.values())

    stops = []
    cursor = 0.0
    for key, _, color in _OUTCOME_META:
        value = counts[key]
        if not value or not total:
            continue
        pct = value / total * 100
        stops.append(f"{color} {cursor:.2f}% {cursor + pct:.2f}%")
        cursor += pct
    gradient = ", ".join(stops) if stops else "#e2e8f0 0% 100%"

    tiles = [f'<div class="stat-tile"><div class="stat-number">{total}</div><div class="stat-label">Total Tests</div></div>']
    for key, label, color in _OUTCOME_META:
        value = counts[key]
        if key not in ("passed", "failed") and not value:
            continue
        tiles.append(
            f'<div class="stat-tile" style="--tile-accent:{color}">'
            f'<div class="stat-number">{value}</div><div class="stat-label">{html.escape(label)}</div></div>'
        )

    legend_items = []
    for key, label, color in _OUTCOME_META:
        value = counts[key]
        if not value:
            continue
        pct = (value / total * 100) if total else 0
        legend_items.append(
            f'<li><span class="dot" style="background:{color}"></span>'
            f"{html.escape(label)} <b>{value}</b> "
            f'<span class="pct">({pct:.1f}%)</span></li>'
        )

    return (
        '<div class="report-block overview-summary"><h4>Test Run Overview</h4>'
        f'<div class="stat-tiles">{"".join(tiles)}</div>'
        '<div class="donut-row">'
        f'<div class="donut" style="background: conic-gradient({gradient})">'
        f'<div class="donut-hole"><span class="donut-total">{total}</span>'
        '<span class="donut-caption">Total</span></div></div>'
        f'<ul class="donut-legend">{"".join(legend_items)}</ul>'
        "</div></div>"
    )


def _build_type_cards_block():
    if not _observed_test_types:
        return ""

    cards = []
    for name in TEST_TYPE_MARKERS:
        if name not in _observed_test_types:
            continue
        stats = _type_stats[name]
        total = stats["passed"] + stats["failed"] + stats["xfailed"]
        pass_rate = (stats["passed"] / total * 100) if total else 0
        accent = TEST_TYPE_ACCENTS.get(name, "#64748b")
        gradient = (
            f"{accent} 0% {pass_rate:.2f}%, #e2e8f0 {pass_rate:.2f}% 100%"
            if total else "#e2e8f0 0% 100%"
        )
        cards.append(
            f'<div class="type-card" data-type="{name}" style="--card-accent:{accent}">'
            f'<div class="type-card__header"><h5>{html.escape(name.capitalize())} Tests</h5>'
            f'<span class="type-card__badge">{stats["passed"]} / {total} Passed</span></div>'
            '<div class="type-card__body">'
            f'<div class="type-card__rate"><div class="rate-number">{pass_rate:.1f}%</div>'
            '<div class="rate-label">Pass Rate</div>'
            f'<div class="type-card__legend">'
            f'<div><span class="dot" style="background:{accent}"></span>Passed <b>{stats["passed"]}</b></div>'
            f'<div><span class="dot" style="background:#dc2626"></span>Failed <b>{stats["failed"]}</b></div>'
            f'<div><span class="dot" style="background:#7c3aed"></span>XFailed <b>{stats["xfailed"]}</b></div>'
            "</div></div>"
            f'<div class="donut donut--sm" style="background: conic-gradient({gradient})">'
            f'<div class="donut-hole"><span class="donut-total">{total}</span>'
            '<span class="donut-caption">Total</span></div></div>'
            "</div></div>"
        )

    tabs = ['<button class="type-tab active" data-type="">All</button>']
    for name in TEST_TYPE_MARKERS:
        if name in _observed_test_types:
            tabs.append(f'<button class="type-tab" data-type="{name}">{html.escape(name.capitalize())}</button>')

    return (
        '<div class="report-block type-summary">'
        f'<div class="type-cards">{"".join(cards)}</div>'
        f'<div class="type-tabs">{"".join(tabs)}</div>'
        "</div>"
    )


def pytest_html_results_summary(prefix, summary, postfix, session):
    if not _feature_stats:
        return

    prefix.append(_build_overview_block(session))
    prefix.append(_build_type_cards_block())

    rows = []
    for name in sorted(_feature_stats):
        stats = _feature_stats[name]
        total = stats["passed"] + stats["failed"] + stats["xfailed"]
        pass_pct = (stats["passed"] / total * 100) if total else 0
        rows.append(
            f'<tr class="feature-row-link" data-feature="{html.escape(name)}" title="View {html.escape(name)} test cases">'
            f"<td>{html.escape(name)}</td>"
            f"<td>{html.escape(_feature_descriptions.get(name, ''))}</td>"
            f"<td>{total}</td>"
            f"<td>{stats['passed']}</td>"
            f"<td class=\"{'has-failures' if stats['failed'] else ''}\">{stats['failed']}</td>"
            f"<td>{stats['xfailed']}</td>"
            f"<td>{pass_pct:.1f}%</td>"
            "</tr>"
        )

    grand_total = {"passed": 0, "failed": 0, "xfailed": 0}
    for stats in _feature_stats.values():
        for key in grand_total:
            grand_total[key] += stats[key]
    grand_sum = sum(grand_total.values())
    grand_pct = (grand_total["passed"] / grand_sum * 100) if grand_sum else 0

    prefix.append(
        '<div class="report-block feature-summary"><h4>Feature-wise Summary</h4>'
        '<table class="feature-summary-table"><thead><tr>'
        "<th>Feature</th><th>Description</th><th>Total</th><th>Passed</th>"
        "<th>Failed</th><th>XFailed</th><th>Pass %</th>"
        "</tr></thead><tbody>" + "".join(rows) +
        '<tr class="totals-row feature-row-link" data-feature="" title="View all test cases">'
        f"<td>Total</td><td></td><td>{grand_sum}</td><td>{grand_total['passed']}</td>"
        f"<td>{grand_total['failed']}</td><td>{grand_total['xfailed']}</td><td>{grand_pct:.1f}%</td>"
        "</tr>"
        "</tbody></table></div>"
    )

    feature_options = "".join(
        f'<option value="{html.escape(name)}">{html.escape(name)}</option>'
        for name in sorted(_feature_stats)
    )
    prefix.append(
        '<div class="report-block feature-filter">'
        '<h4>Filter by Feature</h4>'
        '<select id="featureFilterSelect"><option value="">All Features</option>'
        + feature_options + "</select></div>"
        "<script>" + _FEATURE_FILTER_SCRIPT + "</script>"
    )


def pytest_html_results_table_header(cells):
    cells.insert(1, "<th>Feature</th>")
    cells.insert(2, "<th>Type</th>")
    cells.insert(3, "<th>Bug</th>")


def pytest_html_results_table_row(report, cells):
    feature_name = getattr(report, "feature_name", "")
    cells.insert(1, f'<td class="col-feature">{html.escape(feature_name)}</td>')

    test_types = getattr(report, "test_types", [])
    if test_types:
        pills = "".join(
            f'<span class="type-pill {t}">{html.escape(t.capitalize())}</span>'
            for t in test_types
        )
    else:
        pills = '<span class="no-bug">—</span>'
    cells.insert(2, (
        f'<td class="col-type" data-types="{html.escape(",".join(test_types))}">{pills}</td>'
    ))

    bug_reason = getattr(report, "bug_reason", None)
    if bug_reason:
        bug_id_match = re.search(r"TC-\d+", bug_reason)
        badge_text = bug_id_match.group(0) if bug_id_match else "Known Bug"
        cell = f'<td class="col-bug"><span class="bug-badge" title="{html.escape(bug_reason)}">{badge_text}</span></td>'
    else:
        cell = '<td class="col-bug no-bug">—</td>'
    cells.insert(3, cell)


# -----------------------
# BDD dashboard: write reports/bdd_report.html once the session ends —
# only when BDD scenarios actually ran, so a plain `pytest tests` run
# doesn't blank out an existing dashboard from a prior `pytest
# step_defs` run.
# -----------------------

_session_start_time = None


def pytest_sessionstart(session):
    global _session_start_time
    _session_start_time = time.time()


def pytest_sessionfinish(session, exitstatus):
    if not bdd_dashboard.has_scenarios():
        return
    duration = time.time() - _session_start_time
    os.makedirs("reports", exist_ok=True)
    bdd_dashboard.write_dashboard("reports/bdd_report.html", duration)