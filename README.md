# ParaBank Automation

Playwright + pytest + pytest-bdd test automation against the [ParaBank](https://parabank.parasoft.com/parabank) demo banking site, split into a reusable **framework layer** and a per-product **test layer** so a second product can be onboarded without touching the framework at all.

The whole suite is **async end to end** — UI (Playwright's async API) and REST (httpx.AsyncClient) alike — and includes a dedicated **cross-validation layer** that drives an action through the UI and independently re-verifies the resulting state through the REST API, so frontend and backend are proven to agree rather than each just independently reporting success.

## Architecture

```
framework/                  # product-agnostic — no ParaBank references anywhere in here
├── core/
│   ├── base_page.py         # generic async POM keywords: fill, click, get_text, is_visible,
│   │                        # select_option, check/uncheck, hover, upload_file,
│   │                        # drag_and_drop, switch_to_frame, get_table_as_list,
│   │                        # verify_text_equals, wait_until_visible/enabled...
│   └── driver_factory.py    # session-scoped Playwright async browser/context/page fixtures
│                            # (one shared event loop for the whole run — see
│                            # get_session_loop()); pytest.ini pins
│                            # asyncio_default_fixture/test_loop_scope=session for this
├── api/
│   ├── api_client.py        # thin async httpx wrapper: base URL, client, get/post/put/delete,
│   │                        # routed through an AsyncRateLimiter
│   └── api_validator.py     # async status-code / JSON-shape assertions
├── data/
│   ├── json_utils.py  csv_utils.py  yaml_utils.py   # take an explicit file path
│   ├── excel_utils.py       # openpyxl read/write
│   └── xml_utils.py         # ElementTree parse/build
├── reporting/
│   ├── logger.py  reporter.py         # logging + per-test step log
│   ├── bdd_dashboard.py                # dark-themed BDD dashboard (reports/bdd_report.html)
│   ├── feature_registry.py             # lets a product register its own run order,
│   │                                    # Feature descriptions, report title, and
│   │                                    # dashboard base_url/headless
│   └── html_report.py                  # pytest-html hooks (Feature summary, type cards,
│                                        # screenshots-on-failure — bridges back into the
│                                        # async Page via get_session_loop() since this
│                                        # hook itself runs synchronously), driven entirely
│                                        # by feature_registry instead of hardcoded data
├── utils/
│   ├── helpers.py  retry.py  waits.py
│   ├── rate_limiter.py       # AsyncRateLimiter: caps concurrent in-flight requests AND
│   │                         # enforces a minimum spacing between request starts, shared
│   │                         # process-wide (not per-client) so pacing holds across the
│   │                         # whole test session, not just within one test
│   └── sync_bridge.py        # @async_step: lets pytest-bdd's @given/@when/@then
│                              # functions be written as `async def` even though
│                              # pytest-bdd itself calls steps synchronously
└── config/
    └── base_config.py       # generic HEADLESS/TIMEOUT env reads + get_base_url() helper

products/
└── parabank/
    ├── ui/                  # Playwright UI suite (async)
    │   ├── pages/            # async Page Objects, extending framework.core.base_page.BasePage
    │   │                     # via parabank_base_page.ParaBankBasePage
    │   ├── tests/            # plain-pytest suite (registration, login, transfers, ...)
    │   ├── features/  step_defs/   # pytest-bdd regression flow (shared session/state),
    │   │                            # step functions bridged via framework.utils.sync_bridge
    │   ├── data/              # config.yaml (scenario data), users.json, login.csv
    │   ├── config.py          # BASE_URL, wired to framework.config.base_config
    │   └── conftest.py        # ParaBank page fixtures, BDD user-journey fixtures,
    │                          # registers this product's run order/Feature info into
    │                          # framework.reporting.feature_registry
    ├── api/                  # REST suite (async), no browser involved
    │   ├── endpoints/parabank_api.py   # ParaBank REST calls on framework.api.api_client
    │   ├── tests/                       # one status-code-driven test file per module
    │   └── config.py
    └── cross_validation/     # UI<->API agreement suite — reuses the ui/ and api/
        └── tests/             # fixtures as-is (see cross_validation/conftest.py); each
                                # test drives one action through the UI, then independently
                                # re-verifies the resulting state through the REST API

conftest.py                  # root — generic only: driver_factory fixtures, step-log
                              # reset, and the pytest-html/BDD-dashboard hooks (imported
                              # from framework.reporting), shared by every product
pytest.ini                   # testpaths covers every product's tests/ dir; asyncio_mode=auto
```

**The framework layer knows nothing about ParaBank.** Every ParaBank-specific fixture, page object, endpoint, and piece of test data lives under `products/parabank/`. The root `conftest.py` only wires up generic Playwright driver fixtures and reporting hooks — a product's own `conftest.py` (e.g. `products/parabank/ui/conftest.py`) registers its page fixtures and its per-module run order/Feature metadata into `framework.reporting.feature_registry`, so the shared dashboard renders correctly without the framework hardcoding any product's file names.

### Agent layer

```
agents/                     # multi-agent layer, additive to the suite above
├── base_agent.py            # shared interface: BaseAgent.run(task) -> AgentResult
├── orchestrator.py          # CLI: python -m agents.orchestrator run <role> --task "..."
├── ui_automation_agent.py   # the one real LLM agent — drives a browser via browser-use + Claude
├── api_execution_agent.py   # deterministic wrapper around framework.api.api_client
├── validation_agent.py      # deterministic comparison of actual vs. expected data
├── reporting_agent.py       # deterministic wrapper around framework.reporting
└── logging_agent.py         # deterministic wrapper around framework.reporting.logger

skills/                      # reusable capabilities agents import (never the reverse)
constitution/                # rules every agent follows — see constitution/README.md
```

Each agent owns one responsibility instead of one agent doing everything —
see `constitution/agent_roles.md` for the exact boundary of each. Only
`ui_automation_agent` makes real LLM calls; the rest are deterministic
wrappers around the framework code above, built to the same interface so
they can become LLM-driven later without changing how they're invoked.

Run an agent directly:
```bash
python -m agents.orchestrator run logging --task "hello"
python -m agents.orchestrator run api_execution --task get_customer_accounts --param customer_id=12212
```
The UI automation agent's first concrete scenario — register a fresh
customer, then have the agent log in and reach the Accounts Overview page
(graduating an earlier agentic-testing prototype's login demo) — is run
directly rather than through the orchestrator, since it needs a real
`verify` callback:
```bash
python -m agents.ui_automation_agent
```
It additionally needs `ANTHROPIC_API_KEY` (copy `.env.example` to `.env`
and fill it in) — it costs real API usage and its step count is capped by
`AGENT_MAX_STEPS` (default 15, see `constitution/safety_limits.md`).

This layer does not change how the deterministic suite above runs —
`pytest` behaves exactly as documented below, with `agents/tests` added to
`testpaths` for the agent layer's own (LLM-free) unit tests.

### Async conventions

- Every function that performs I/O (an HTTP call, a Playwright action) is `async def` and awaited by its caller, down to the framework layer. Pure computed properties (e.g. `BasePage.current_url`) stay plain sync — there's nothing to await there.
- **Rate limiting, not raw speed.** The public ParaBank demo fronts itself with Cloudflare, which 429s a fast/bursty client (confirmed live — trips reliably within seconds without throttling). Async here is about letting request latency overlap, not about firing requests as fast as possible: `framework.utils.rate_limiter.AsyncRateLimiter` caps how many requests may be in flight at once (`max_concurrent`, small — 1–2) and enforces a minimum spacing between request *starts* (`min_interval`), and both limits are shared process-wide so they hold across the entire test session rather than resetting at every test's fresh `ApiClient` instance.
- **Pass/fail dispatch is explicit `match`/`case` on the real outcome**, not a bare `assert` buried in a branch — each API test matches on `response.status_code`, with every expected code as its own `case` (including documented negative-path codes like ParaBank's `400` for "not found") and a catch-all `case other` that fails loudly on anything unanticipated, so an unexpected status is a clear, dedicated failure rather than an assertion buried three lines deep.
- **pytest-bdd bridge**: pytest-bdd 7.x has no native async step support — it calls `@given`/`@when`/`@then` functions synchronously. `framework.utils.sync_bridge.async_step` lets those functions be written as `async def` like everything else, running the coroutine to completion on the same session-scoped event loop the Page objects were created on (`framework.core.driver_factory.get_session_loop()`), not a fresh one — Playwright's async objects can't be awaited from a different loop than the one that created them.

## Running the suite

```bash
pip install -r requirements.txt
playwright install chromium

# Plain-pytest UI suite + REST API suite + UI<->API cross-validation suite
# (testpaths in pytest.ini)
pytest

# pytest-bdd regression flow (shares one browser session end-to-end,
# so it's run separately from the suite above)
pytest products/parabank/ui/step_defs

# Just the REST API layer — no browser involved
pytest products/parabank/api/tests

# Just the UI<->API cross-validation layer
pytest products/parabank/cross_validation/tests
```

Every test is a coroutine (`async def`); `pytest.ini` sets `asyncio_mode = auto` so nothing needs an explicit `@pytest.mark.asyncio`. The API suite is deliberately paced (see Async conventions above) — expect the full run to take noticeably longer than a synchronous suite of the same size would, since that pacing is the trade-off for not tripping the demo site's rate limiter.

Reports land in `reports/report.html` (pytest-html, with a Feature-wise summary and smoke/sanity/regression breakdown) and `reports/bdd_report.html` (the custom BDD dashboard, only written when BDD scenarios actually ran).

Useful env vars: `PARABANK_BASE_URL` (override the target instance), `HEADLESS` (`true`/`false`), `PLAYWRIGHT_TIMEOUT` (ms).

## Onboarding a new product

Adding a second product (say, SauceDemo) needs **zero changes inside `framework/`**:

1. Create `products/saucedemo/ui/` (and/or `products/saucedemo/api/`) mirroring ParaBank's layout: `pages/`, `tests/`, `data/`, a `config.py` that calls `framework.config.base_config.get_base_url("SAUCEDEMO_BASE_URL", "https://...")`, and a `conftest.py`.
2. Give SauceDemo its own page-object base class (like `parabank_base_page.py`) that subclasses `framework.core.base_page.BasePage`, wiring in its own `BASE_URL`/`TIMEOUT`. Its page-object methods should be `async def`/`await` the same way ParaBank's are — `BasePage`'s methods are all async.
3. In `products/saucedemo/ui/conftest.py`, define SauceDemo's page fixtures, then call `register_run_order(...)`, `register_feature_info(...)`, `register_report_title(...)`, and `register_dashboard_context(...)` from `framework.reporting.feature_registry` — the same generic hooks in the root `conftest.py` will pick them up automatically.
4. Add `products/saucedemo/ui/tests` (and `products/saucedemo/api/tests`) to `pytest.ini`'s `testpaths`.

No file under `framework/` needs to change for any of this.
