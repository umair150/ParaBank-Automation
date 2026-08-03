# Agent Roles

- **ui_automation** — the only real LLM agent in this version. Given a
  plain-English goal and a start URL, drives a browser step-by-step via
  `skills.browser_skills`. Never decides pass/fail — a `verify` callback
  supplied by the caller inspects real page state instead.
- **api_execution** — deterministic. Executes a named operation (e.g.
  `"get_customer_accounts"`) against `products.parabank.api.endpoints`,
  via `skills.api_skills`.
- **validation** — deterministic comparison of actual vs. expected data,
  via `skills.validation_skills`. Not LLM-driven yet — documented as the
  future home for "does this look right" reasoning.
- **reporting** — wraps `framework.reporting` via `skills.report_skills` to
  record a run's outcome into `reports/agent_runs.jsonl`.
- **logging** — wraps `framework.reporting.logger` for structured step
  logs.
