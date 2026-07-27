"""Root conftest.py — product-agnostic only.

Playwright driver fixtures + the generic pytest-html/BDD-dashboard
reporting hooks live here so every product under products/ gets them
for free via pytest's hierarchical conftest resolution. Any ParaBank
(or other product) -specific fixtures/data belong in that product's
own conftest.py, e.g. products/parabank/ui/conftest.py.
"""

import os
import time

from framework.core.driver_factory import browser, context, page, playwright_instance  # noqa: F401
from framework.reporting import bdd_dashboard
from framework.reporting.feature_registry import get_dashboard_context, get_report_title
from framework.reporting.html_report import (  # noqa: F401
    pytest_collection_modifyitems,
    pytest_html_report_title,
    pytest_html_results_summary,
    pytest_html_results_table_header,
    pytest_html_results_table_row,
    pytest_runtest_makereport,
)
from framework.reporting.reporter import clear_steps

import pytest


@pytest.fixture(autouse=True)
def _reset_steps():
    """Clears the step log before each test so the HTML report shows
    only the steps that ran during that specific test."""
    clear_steps()
    yield


# -----------------------
# BDD dashboard (reports/bdd_report.html) — see framework/reporting/bdd_dashboard.py.
# pytest-bdd hands these hooks fully-resolved Feature/Scenario/Step
# objects (real step text, tags), which the dashboard groups by
# module/scenario independently of pytest-html's results table.
# -----------------------

def pytest_bdd_before_scenario(request, feature, scenario):
    bdd_dashboard.record_scenario_start(request, feature, scenario)


def pytest_bdd_step_error(request, feature, scenario, step, step_func, step_func_args, exception):
    bdd_dashboard.record_step_error(request, step, exception)


_session_start_time = None


def pytest_sessionstart(session):
    global _session_start_time
    _session_start_time = time.time()


def pytest_sessionfinish(session, exitstatus):
    if not bdd_dashboard.has_scenarios():
        return
    duration = time.time() - _session_start_time
    base_url, headless = get_dashboard_context()
    os.makedirs("reports", exist_ok=True)
    bdd_dashboard.write_dashboard(
        "reports/bdd_report.html", duration,
        title=get_report_title(), base_url=base_url, headless=headless,
    )
