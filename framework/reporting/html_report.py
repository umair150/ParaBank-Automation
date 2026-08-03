"""Generic pytest-html reporting hooks: per-test steps/screenshots,
Feature-wise summary, overview donut, and smoke/sanity/regression type
cards. Driven by framework.reporting.feature_registry rather than any
hardcoded product file names, so this module has no product knowledge.

Root conftest.py imports these hook functions by name (pytest resolves
hooks by attribute name on the conftest module, so a plain import is
enough — no extra wiring needed).
"""

import base64
import html
import os
import re
from collections import defaultdict

import pytest
import pytest_html

from framework.core.driver_factory import get_session_loop
from framework.reporting import bdd_dashboard
from framework.reporting.feature_registry import get_feature_info, get_report_title, get_run_order
from framework.reporting.reporter import get_status_codes, get_steps
from framework.reporting.status_codes import meaning_for, reference_codes, verdict_for

_feature_stats = defaultdict(lambda: {"passed": 0, "failed": 0, "xfailed": 0})
_feature_descriptions = {}

# A test can carry more than one of these at once (e.g. smoke+sanity+regression),
# so the Filter by Type dropdown below is membership-based, not exclusive.
TEST_TYPE_MARKERS = ("smoke", "sanity", "regression")
TEST_TYPE_ACCENTS = {"smoke": "#16a34a", "regression": "#2563eb", "sanity": "#f59e0b"}
_observed_test_types = set()
_type_stats = defaultdict(lambda: {"passed": 0, "failed": 0, "xfailed": 0})


def _feature_display_info(item):
    filename = item.fspath.basename
    return get_feature_info().get(filename, (filename, ""))


def pytest_collection_modifyitems(items):
    run_order = get_run_order()

    def sort_key(item):
        filename = item.fspath.basename
        try:
            return run_order.index(filename)
        except ValueError:
            return len(run_order)

    items.sort(key=sort_key)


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

    observed_codes = set(get_status_codes())
    if observed_codes:
        VERDICT_CLASS = {"EXPECTED": "success", "UNEXPECTED": "danger", "NOT A REAL RESULT": "muted"}
        rows_html = "".join(
            f'<tr class="{"observed" if code in observed_codes else ""}">'
            f"<td>{code}</td><td>{html.escape(meaning_for(code))}</td>"
            f'<td><span class="verdict-badge verdict-{VERDICT_CLASS[verdict_for(code)]}">{verdict_for(code)}</span></td>'
            "</tr>"
            for code in reference_codes(observed_codes)
        )
        extra.append(pytest_html.extras.html(
            '<div class="report-block outcomes"><h4>Possible Outcomes &amp; Interpretation</h4>'
            '<table class="outcomes-table"><thead><tr>'
            "<th>Status Code</th><th>Meaning</th><th>Verdict</th>"
            f"</tr></thead><tbody>{rows_html}</tbody></table></div>"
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
        loop = get_session_loop()
        if page and loop:
            os.makedirs("screenshots", exist_ok=True)
            image_bytes = loop.run_until_complete(page.screenshot(path=f"screenshots/{item.name}.png"))
            image_b64 = base64.b64encode(image_bytes).decode("ascii")
            extra.append(pytest_html.extras.image(image_b64, name="Screenshot"))

    report.extra = extra


def pytest_html_report_title(report):
    report.title = get_report_title()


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
