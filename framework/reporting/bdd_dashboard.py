"""Custom dark-themed BDD dashboard (reports/bdd_report.html).

Built independently of pytest-html: pytest-bdd's own hooks hand us
fully-resolved Feature/Scenario/Step objects (real step text, tags,
line numbers), which is a much better fit for a Feature -> Scenario
drilldown than pytest-html's flat one-row-per-test table. So this
renders its own self-contained page instead of trying to bend
pytest-html's template to that shape.

Product-agnostic: title/base_url/headless are passed in by whichever
product's conftest.py drives the run, rather than imported from a
specific product's config module.

Wiring (see the product's conftest.py):
  - pytest_bdd_before_scenario -> record_scenario_start
  - pytest_bdd_step_error      -> record_step_error
  - pytest_runtest_makereport  -> finalize_scenario (status/duration)
  - pytest_sessionfinish       -> write_dashboard, only if any BDD
    scenario actually ran this session (a plain non-BDD run must not
    blank out an existing bdd_report.html).
"""

import html
import json
import re
from collections import OrderedDict, defaultdict

_records = OrderedDict()  # nodeid -> scenario record, in start order
_module_scenario_count = defaultdict(int)
_module_abbreviations = {}
_used_abbreviations = set()

_KEYWORD_COLORS = {
    "Given": "#34d399",
    "When": "#fbbf24",
    "Then": "#60a5fa",
    "And": "#22d3ee",
    "But": "#f472b6",
}


def _abbreviate_module(name: str) -> str:
    """Derives a short, stable, unique module code from a Feature name,
    e.g. "Accounts Overview" -> "AOV" — mirrors how the scenario IDs in
    the target design (@TC-AOV-001) read.
    """
    if name in _module_abbreviations:
        return _module_abbreviations[name]

    words = re.findall(r"[A-Za-z]+", name)
    if not words:
        candidate = "GEN"
    else:
        initials = "".join(w[0] for w in words).upper()
        candidate = initials[:3]
        pad_source = words[-1][1:]
        i = 0
        while len(candidate) < 3 and i < len(pad_source):
            candidate += pad_source[i].upper()
            i += 1

    base, suffix = candidate, 2
    while candidate in _used_abbreviations:
        candidate = f"{base[:2]}{suffix}"
        suffix += 1

    _used_abbreviations.add(candidate)
    _module_abbreviations[name] = candidate
    return candidate


def record_scenario_start(request, feature, scenario) -> None:
    """pytest_bdd_before_scenario hook target."""
    module_name = feature.name or feature.rel_filename
    _module_scenario_count[module_name] += 1
    scenario_id = f"TC-{_abbreviate_module(module_name)}-{_module_scenario_count[module_name]:03d}"

    rel = feature.rel_filename.replace("\\", "/").lstrip("/")
    feature_file = rel

    _records[request.node.nodeid] = {
        "module": module_name,
        "feature_file": feature_file.replace("/", "\\"),
        "scenario_id": scenario_id,
        "name": scenario.name,
        "steps": [(step.keyword.strip(), step.name) for step in scenario.steps],
        "error": None,
        "failed_step": None,
    }


def record_step_error(request, step, exception) -> None:
    """pytest_bdd_step_error hook target."""
    record = _records.get(request.node.nodeid)
    if record is not None:
        record["failed_step"] = step.name
        record["error"] = str(exception).strip().splitlines()[0] if str(exception).strip() else "Assertion failed"


def finalize_scenario(item, report) -> None:
    """Called from pytest_runtest_makereport once a BDD scenario's
    'call' phase has a result — fills in the pass/fail + timing that
    weren't known yet at record_scenario_start.
    """
    record = _records.get(item.nodeid)
    if record is None:
        return
    record["duration_ms"] = round(report.duration * 1000)
    record["passed"] = bool(report.passed or getattr(report, "wasxfail", None) is not None)


def has_scenarios() -> bool:
    return bool(_records)


def _pick_expected_step(steps):
    """The scenario's core action (the When step) is what the report
    describes as "expected" — falls back to the last step when a
    scenario has no When (background-only / pure-assertion scenarios).
    """
    for keyword, text in steps:
        if keyword == "When":
            return keyword, text
    return steps[-1] if steps else ("Then", "the scenario completes")


def _highlight_json(pretty: str) -> str:
    escaped = html.escape(pretty)
    escaped = re.sub(
        r'"([^"&]+)":',
        r'<span class="json-key">"\1"</span>:',
        escaped,
    )
    escaped = re.sub(
        r': "([^"&]*)"',
        r': <span class="json-str">"\1"</span>',
        escaped,
    )
    return escaped


def _render_test_data(record, base_url: str, headless: bool) -> str:
    payload = {
        "scenarioId": f"@{record['scenario_id']}",
        "module": record["module"],
        "executionMode": "Single Shared Browser Context",
        "environment": {
            "baseUrl": base_url.rstrip("/") + "/" if base_url else "",
            "browser": "Chromium Desktop" + (" (Headless)" if headless else ""),
            "viewport": "1280x720",
        },
    }
    pretty = json.dumps(payload, indent=2)
    return (
        '<div class="panel">'
        '<div class="panel-head"><span class="panel-icon">📦</span>TEST DATA</div>'
        f'<pre class="json-block">{_highlight_json(pretty)}</pre>'
        "</div>"
    )


def _render_steps(record) -> str:
    items = []
    for i, (keyword, text) in enumerate(record["steps"], start=1):
        color = _KEYWORD_COLORS.get(keyword, "#e2e8f0")
        failed = record["failed_step"] == text
        css = " step-failed" if failed else ""
        items.append(
            f'<li class="{css.strip()}"><span class="step-index">{i}.</span> '
            f'<b style="color:{color}">{html.escape(keyword)}</b> {html.escape(text)}</li>'
        )
    return (
        '<div class="panel">'
        '<div class="panel-head"><span class="panel-icon">📝</span>EXECUTION STEPS</div>'
        f'<ol class="steps-list">{"".join(items)}</ol>'
        "</div>"
    )


def _render_expected(record) -> str:
    keyword, text = _pick_expected_step(record["steps"])
    body = (
        f'The framework expects: &quot;{html.escape(keyword)} {html.escape(text)}&quot;. '
        "The application DOM should render the target locator and respond within "
        "timeout limits without application errors."
    )
    return (
        '<div class="panel">'
        '<div class="panel-head"><span class="panel-icon">🎯</span>EXPECTED RESULT</div>'
        f'<div class="expected-box">{body}</div>'
        "</div>"
    )


def _render_actual(record) -> str:
    duration = record.get("duration_ms", 0)
    passed = record.get("passed", False)
    status_label = "SUCCESS" if passed else "FAILURE"
    if passed:
        body = (
            f"Scenario completed successfully in {duration}ms. All step assertions "
            "matched expected locators, text, and response parameters without error."
        )
        badge = '<div class="actual-badge actual-pass">✅ PASSED</div>'
        box_css = "actual-box actual-box-pass"
    else:
        failed_step = record.get("failed_step") or "an execution step"
        error = html.escape(record.get("error") or "Assertion failed")
        body = (
            f'Scenario failed after {duration}ms at step &quot;{html.escape(failed_step)}&quot;. '
            f"{error}"
        )
        badge = '<div class="actual-badge actual-fail">❌ FAILED</div>'
        box_css = "actual-box actual-box-fail"
    return (
        '<div class="panel">'
        f'<div class="panel-head"><span class="panel-icon">🔍</span>ACTUAL RESULT ({status_label})</div>'
        f'<div class="{box_css}">{badge}{body}</div>'
        "</div>"
    )


def _render_scenario(record, base_url: str, headless: bool) -> str:
    passed = record.get("passed", False)
    status_pill = (
        '<span class="pill pill-pass">PASSED</span>' if passed else '<span class="pill pill-fail">FAILED</span>'
    )
    duration = record.get("duration_ms", 0)
    body = (
        '<div class="scenario-grid">'
        f"{_render_test_data(record, base_url, headless)}{_render_steps(record)}"
        f"{_render_expected(record)}{_render_actual(record)}"
        "</div>"
    )
    return (
        '<div class="scenario">'
        '<div class="scenario-header">'
        '<span class="chevron">▶</span>'
        f'<span class="scenario-id">@{record["scenario_id"]}</span>'
        f'<span class="scenario-name">{html.escape(record["name"])}</span>'
        '<span class="scenario-meta">'
        f'<span class="duration">{duration}ms</span>{status_pill}'
        "</span>"
        "</div>"
        f'<div class="scenario-body">{body}</div>'
        "</div>"
    )


def _render_module(module_name, records, base_url: str, headless: bool) -> str:
    total = len(records)
    passed = sum(1 for r in records if r.get("passed"))
    failed = total - passed
    overall_pill = (
        '<span class="pill pill-fail">FAILED</span>' if failed else '<span class="pill pill-pass">PASSED</span>'
    )
    scenarios_html = "".join(_render_scenario(r, base_url, headless) for r in records)
    feature_file = records[0]["feature_file"] if records else ""
    return (
        '<div class="module">'
        '<div class="module-header">'
        '<span class="chevron">▶</span>'
        f'<span class="module-name">{html.escape(module_name)}</span>'
        f'<span class="feature-file">{html.escape(feature_file)}</span>'
        '<span class="module-meta">'
        f"Total: <b>{total}</b> | Passed: <b>{passed}</b> | Failed: <b>{failed}</b> "
        f"{overall_pill}"
        "</span>"
        "</div>"
        f'<div class="module-body">{scenarios_html}</div>'
        "</div>"
    )


def _format_duration(seconds: float) -> str:
    minutes, secs = divmod(round(seconds), 60)
    return f"{minutes}m {secs}s" if minutes else f"{secs}s"


_CSS = """
:root {
  --bg: #f8fafc;
  --card-bg: #ffffff;
  --card-border: #e2e8f0;
  --text: #0f172a;
  --text-muted: #64748b;
  --blue: #0284c7;
  --green: #16a34a;
  --red: #dc2626;
  --amber: #d97706;
  --hover: rgba(15,23,42,0.035);
  --tint: rgba(15,23,42,0.03);
}
* { box-sizing: border-box; }
body {
  margin: 0;
  background: var(--bg);
  color: var(--text);
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
  padding: 24px 32px 60px;
}
.stat-row {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 16px;
  margin-bottom: 20px;
}
.stat-card {
  background: var(--card-bg);
  border: 1px solid var(--card-border);
  border-radius: 10px;
  padding: 16px 20px;
}
.stat-label {
  font-size: 11px;
  letter-spacing: .06em;
  color: var(--text-muted);
  font-weight: 600;
}
.stat-value { font-size: 30px; font-weight: 700; margin: 6px 0 4px; }
.stat-value.blue { color: var(--blue); }
.stat-value.green { color: var(--green); }
.stat-value.red { color: var(--red); }
.stat-caption { font-size: 12px; color: var(--text-muted); }
.stat-caption.green { color: var(--green); }
.stat-caption.red { color: var(--red); }

.health-card {
  background: var(--card-bg);
  border: 1px solid var(--card-border);
  border-radius: 10px;
  padding: 16px 20px;
  margin-bottom: 24px;
}
.health-head {
  display: flex;
  justify-content: space-between;
  margin-bottom: 10px;
  font-size: 13px;
}
.health-bar {
  height: 10px;
  border-radius: 6px;
  overflow: hidden;
  display: flex;
  background: var(--card-border);
}
.health-bar .pass { background: var(--green); }
.health-bar .fail { background: var(--red); }

.section-head {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  margin: 28px 0 12px;
}
.section-head h2 {
  font-size: 16px;
  letter-spacing: .04em;
  margin: 0;
}
.section-head .hint { font-size: 12px; color: var(--text-muted); }

.module {
  background: var(--card-bg);
  border: 1px solid var(--card-border);
  border-radius: 10px;
  margin-bottom: 14px;
  overflow: hidden;
}
.module-header, .scenario-header {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 14px 18px;
  cursor: pointer;
  user-select: none;
}
.module-header:hover, .scenario-header:hover { background: var(--hover); }
.chevron {
  color: var(--blue);
  font-size: 11px;
  transition: transform .15s ease;
  flex: none;
}
.module.open > .module-header .chevron,
.scenario.open > .scenario-header .chevron { transform: rotate(90deg); }
.module-name { font-weight: 700; font-size: 14px; }
.feature-file {
  font-family: "Cascadia Code", Consolas, monospace;
  font-size: 11px;
  color: var(--text-muted);
  background: var(--tint);
  border: 1px solid var(--card-border);
  border-radius: 6px;
  padding: 2px 8px;
}
.module-meta {
  margin-left: auto;
  font-size: 12px;
  color: var(--text-muted);
  display: flex;
  align-items: center;
  gap: 10px;
  white-space: nowrap;
}
.pill {
  font-size: 10px;
  font-weight: 700;
  letter-spacing: .04em;
  padding: 3px 10px;
  border-radius: 999px;
}
.pill-pass { background: rgba(52,211,153,0.15); color: var(--green); border: 1px solid rgba(52,211,153,0.4); }
.pill-fail { background: rgba(248,113,113,0.15); color: var(--red); border: 1px solid rgba(248,113,113,0.4); }

.module-body { display: none; border-top: 1px solid var(--card-border); }
.module.open > .module-body { display: block; }

.scenario { border-top: 1px solid var(--card-border); }
.scenario:first-child { border-top: none; }
.scenario-id {
  font-family: "Cascadia Code", Consolas, monospace;
  font-size: 11px;
  color: var(--blue);
  background: rgba(56,189,248,0.1);
  border: 1px solid rgba(56,189,248,0.35);
  border-radius: 6px;
  padding: 2px 8px;
}
.scenario-name { font-weight: 600; font-size: 13px; }
.scenario-meta {
  margin-left: auto;
  display: flex;
  align-items: center;
  gap: 12px;
  font-size: 12px;
  color: var(--text-muted);
  white-space: nowrap;
}
.scenario-body { display: none; padding: 0 18px 18px; }
.scenario.open > .scenario-body { display: block; }

.scenario-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 14px;
}
.panel {
  background: var(--tint);
  border: 1px solid var(--card-border);
  border-radius: 8px;
  padding: 14px;
}
.panel-head {
  font-size: 11px;
  font-weight: 700;
  letter-spacing: .05em;
  color: var(--text-muted);
  margin-bottom: 10px;
  display: flex;
  align-items: center;
  gap: 6px;
}
.json-block {
  margin: 0;
  font-family: "Cascadia Code", Consolas, monospace;
  font-size: 12px;
  line-height: 1.6;
  background: #0a0f1c;
  border: 1px solid var(--card-border);
  border-radius: 6px;
  padding: 12px;
  overflow-x: auto;
  color: #cbd5e1;
}
.json-key { color: #7dd3fc; }
.json-str { color: #fca5a5; }

.steps-list { margin: 0; padding-left: 0; list-style: none; }
.steps-list li { margin-bottom: 8px; font-size: 13px; color: var(--text); }
.steps-list li.step-failed { color: var(--red); }
.step-index { color: var(--text-muted); }

.expected-box {
  background: #eef1f6;
  color: #1e293b;
  border-radius: 6px;
  padding: 12px 14px;
  font-size: 13px;
  line-height: 1.5;
}

.actual-box {
  border-radius: 6px;
  padding: 12px 14px;
  font-size: 13px;
  line-height: 1.5;
}
.actual-box-pass { background: rgba(22,163,74,0.07); border: 1px solid rgba(22,163,74,0.3); color: #14532d; }
.actual-box-fail { background: rgba(220,38,38,0.07); border: 1px solid rgba(220,38,38,0.3); color: #7f1d1d; }
.actual-badge { font-weight: 700; font-size: 13px; margin-bottom: 6px; }
.actual-pass { color: var(--green); }
.actual-fail { color: var(--red); }

h1.dashboard-title {
  font-size: 20px;
  margin: 0 0 20px;
  color: var(--text);
}
"""

_JS = """
document.addEventListener('DOMContentLoaded', function () {
  document.querySelectorAll('.module-header').forEach(function (header) {
    header.addEventListener('click', function () {
      header.parentElement.classList.toggle('open');
    });
  });
  document.querySelectorAll('.scenario-header').forEach(function (header) {
    header.addEventListener('click', function (e) {
      e.stopPropagation();
      header.parentElement.classList.toggle('open');
    });
  });
});
"""


def build_dashboard_html(total_duration_seconds: float, title: str = "BDD Test Dashboard",
                          base_url: str = "", headless: bool = True) -> str:
    records = list(_records.values())
    total = len(records)
    passed = sum(1 for r in records if r.get("passed"))
    failed = total - passed
    pass_pct = (passed / total * 100) if total else 0

    modules = OrderedDict()
    for r in records:
        modules.setdefault(r["module"], []).append(r)

    modules_html = "".join(_render_module(name, recs, base_url, headless) for name, recs in modules.items())

    fail_width = 100 - pass_pct
    health_bar = (
        '<div class="health-bar">'
        f'<div class="pass" style="width:{pass_pct:.2f}%"></div>'
        f'<div class="fail" style="width:{fail_width:.2f}%"></div>'
        "</div>"
    ) if total else '<div class="health-bar"><div class="pass" style="width:100%"></div></div>'

    return f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8"/>
<title>{html.escape(title)}</title>
<style>{_CSS}</style>
</head>
<body>
<h1 class="dashboard-title">{html.escape(title)}</h1>

<div class="stat-row">
  <div class="stat-card">
    <div class="stat-label">TOTAL SCENARIOS</div>
    <div class="stat-value blue">{total}</div>
    <div class="stat-caption">{len(modules)} Testing Modules</div>
  </div>
  <div class="stat-card">
    <div class="stat-label">PASSED SCENARIOS</div>
    <div class="stat-value green">{passed}</div>
    <div class="stat-caption green">{pass_pct:.1f}% Success Rate</div>
  </div>
  <div class="stat-card">
    <div class="stat-label">FAILED SCENARIOS</div>
    <div class="stat-value red">{failed}</div>
    <div class="stat-caption red">Strict Assertions Enabled</div>
  </div>
  <div class="stat-card">
    <div class="stat-label">TOTAL DURATION</div>
    <div class="stat-value blue">{_format_duration(total_duration_seconds)}</div>
    <div class="stat-caption">Sequential Single-Session</div>
  </div>
</div>

<div class="health-card">
  <div class="health-head">
    <span>Suite Execution Health</span>
    <span><b>{pass_pct:.1f}% Passed</b></span>
  </div>
  {health_bar}
</div>

<div class="section-head">
  <h2>📦 TEST MODULES &amp; SCENARIOS</h2>
  <span class="hint">Click any module or scenario to expand details</span>
</div>

{modules_html}

<script>{_JS}</script>
</body>
</html>
"""


def write_dashboard(path, total_duration_seconds: float, title: str = "BDD Test Dashboard",
                     base_url: str = "", headless: bool = True) -> None:
    html_str = build_dashboard_html(total_duration_seconds, title=title, base_url=base_url, headless=headless)
    with open(path, "w", encoding="utf-8") as f:
        f.write(html_str)
