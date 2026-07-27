# ParaBank Automation

Playwright + pytest + pytest-bdd test automation against the [ParaBank](https://parabank.parasoft.com/parabank) demo banking site, split into a reusable **framework layer** and a per-product **test layer** so a second product can be onboarded without touching the framework at all.

## Architecture

```
framework/                  # product-agnostic — no ParaBank references anywhere in here
├── core/
│   ├── base_page.py         # generic POM keywords: fill, click, get_text, is_visible,
│   │                        # select_option, check/uncheck, hover, upload_file,
│   │                        # drag_and_drop, switch_to_frame, get_table_as_list,
│   │                        # verify_text_equals, wait_until_visible/enabled...
│   └── driver_factory.py    # session-scoped Playwright browser/context/page fixtures
├── api/
│   ├── api_client.py        # thin requests wrapper: base URL, session, get/post/put/delete
│   └── api_validator.py     # status-code / JSON-shape assertions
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
│                                        # screenshots-on-failure), driven entirely by
│                                        # feature_registry instead of hardcoded data
├── utils/
│   └── helpers.py  retry.py  waits.py
└── config/
    └── base_config.py       # generic HEADLESS/TIMEOUT env reads + get_base_url() helper

products/
└── parabank/
    ├── ui/                  # Playwright UI suite
    │   ├── pages/            # Page Objects, extending framework.core.base_page.BasePage
    │   │                     # via parabank_base_page.ParaBankBasePage
    │   ├── tests/            # plain-pytest suite (registration, login, transfers, ...)
    │   ├── features/  step_defs/   # pytest-bdd regression flow (shared session/state)
    │   ├── data/              # config.yaml (scenario data), users.json, login.csv
    │   ├── config.py          # BASE_URL, wired to framework.config.base_config
    │   └── conftest.py        # ParaBank page fixtures, BDD user-journey fixtures,
    │                          # registers this product's run order/Feature info into
    │                          # framework.reporting.feature_registry
    └── api/                  # REST suite, no browser involved
        ├── endpoints/parabank_api.py   # ParaBank REST calls on framework.api.api_client
        ├── tests/                       # login/registration/accounts REST tests
        └── config.py

conftest.py                  # root — generic only: driver_factory fixtures, step-log
                              # reset, and the pytest-html/BDD-dashboard hooks (imported
                              # from framework.reporting), shared by every product
pytest.ini                   # testpaths covers every product's tests/ dir
```

**The framework layer knows nothing about ParaBank.** Every ParaBank-specific fixture, page object, endpoint, and piece of test data lives under `products/parabank/`. The root `conftest.py` only wires up generic Playwright driver fixtures and reporting hooks — a product's own `conftest.py` (e.g. `products/parabank/ui/conftest.py`) registers its page fixtures and its per-module run order/Feature metadata into `framework.reporting.feature_registry`, so the shared dashboard renders correctly without the framework hardcoding any product's file names.

## Running the suite

```bash
pip install -r requirements.txt
playwright install chromium

# Plain-pytest UI suite + REST API suite (testpaths in pytest.ini)
pytest

# pytest-bdd regression flow (shares one browser session end-to-end,
# so it's run separately from the suite above)
pytest products/parabank/ui/step_defs

# Just the REST API layer — no browser involved
pytest products/parabank/api/tests
```

Reports land in `reports/report.html` (pytest-html, with a Feature-wise summary and smoke/sanity/regression breakdown) and `reports/bdd_report.html` (the custom BDD dashboard, only written when BDD scenarios actually ran).

Useful env vars: `PARABANK_BASE_URL` (override the target instance), `HEADLESS` (`true`/`false`), `PLAYWRIGHT_TIMEOUT` (ms).

## Onboarding a new product

Adding a second product (say, SauceDemo) needs **zero changes inside `framework/`**:

1. Create `products/saucedemo/ui/` (and/or `products/saucedemo/api/`) mirroring ParaBank's layout: `pages/`, `tests/`, `data/`, a `config.py` that calls `framework.config.base_config.get_base_url("SAUCEDEMO_BASE_URL", "https://...")`, and a `conftest.py`.
2. Give SauceDemo its own page-object base class (like `parabank_base_page.py`) that subclasses `framework.core.base_page.BasePage`, wiring in its own `BASE_URL`/`TIMEOUT`.
3. In `products/saucedemo/ui/conftest.py`, define SauceDemo's page fixtures, then call `register_run_order(...)`, `register_feature_info(...)`, `register_report_title(...)`, and `register_dashboard_context(...)` from `framework.reporting.feature_registry` — the same generic hooks in the root `conftest.py` will pick them up automatically.
4. Add `products/saucedemo/ui/tests` (and `products/saucedemo/api/tests`) to `pytest.ini`'s `testpaths`.

No file under `framework/` needs to change for any of this.
