# AI Agent Architecture — Design Spec

Date: 2026-08-03

## Purpose

Extend ParaBank-Automation with a modular, multi-agent layer: specialized agents
each own one responsibility (UI automation, API execution, validation,
reporting, logging) instead of one agent handling everything. Agents draw on
reusable `skills/` and are bound by rules defined in `constitution/`. This is
additive — the existing deterministic `framework/` + `products/parabank/`
suite is untouched and keeps running exactly as it does today.

## Background

- The main suite (`framework/`, `products/parabank/`) is a deterministic,
  async Playwright + pytest + httpx test framework. No LLM involved at
  test-run time.
- `agentic-poc/` was a standalone, gitignored-venv proof of concept showing
  **runtime agentic testing**: an LLM (via `browser-use` + the Anthropic API)
  decides browser actions step-by-step from a plain-English goal, with one
  hard rule — the agent never decides pass/fail; deterministic assertion code
  always makes that call. This spec graduates that proof of concept into a
  permanent part of the repo rather than leaving it as an isolated experiment.

## What "agent" means here

Each specialized agent is a **real LLM-backed or deterministic worker with one
owned responsibility**, not just a naming convention over a plain function.
For this MVP, only the UI automation agent makes real LLM calls at run time
(generalizing `agentic-poc`'s login-only demo to arbitrary goals). The other
four agents are deterministic wrappers around today's `framework/` code,
built to the same interface, so they can become LLM-driven later without
changing how they're invoked.

## Folder structure

```
agents/
├── base_agent.py            # shared interface: BaseAgent.run(task) -> AgentResult
├── orchestrator.py          # CLI: python -m agents.orchestrator run <role> --goal "..." ...
├── ui_automation_agent.py   # REAL LLM agent — generalizes agentic-poc's browser-use login test
├── api_execution_agent.py   # deterministic wrapper around framework.api.api_client
├── validation_agent.py      # deterministic wrapper around framework.api.api_validator + assertions
├── reporting_agent.py       # deterministic wrapper around framework.reporting
├── logging_agent.py         # deterministic wrapper around framework.reporting.logger
└── tests/                   # unit tests for the deterministic agents (run in normal pytest)

skills/
├── browser_skills.py        # reusable browser-action primitives (navigate/click/fill/read_dom...)
├── api_skills.py            # reusable REST call wrappers
├── report_skills.py         # reusable report-building helpers
└── validation_skills.py     # reusable assertion/check helpers

constitution/
├── README.md                # what this is, how it's loaded, how to add a rule
├── core_principles.md       # e.g. "agents never decide pass/fail", async conventions
├── agent_roles.md           # one entry per agent: exact responsibility + non-responsibility
└── safety_limits.md         # MAX_STEPS, cost caps (carried over from agentic-poc's config.py)
```

`agents/` and `skills/` live at repo root, as siblings to `framework/` and
`products/`, since they cut across both. `skills/` is only ever imported by
`agents/` — skills never import agents, so there is no circular coupling.
`constitution/` is loaded by `base_agent.py` at agent construction: LLM
agents get the relevant rule text folded into their system prompt;
deterministic agents reference it as documentation for now, with a
documented path to becoming functionally enforced once they too become
LLM-driven.

## Agent responsibilities

- **UI automation agent** — the only real LLM agent for now. Given a plain-
  English goal and a start URL, drives the browser step-by-step via
  `skills/browser_skills.py`. Never decides pass/fail — mirrors
  `agentic-poc`'s hard rule.
- **API execution agent** — deterministic. Executes a named operation (e.g.
  `"get_accounts"`) against `products/parabank/api/endpoints`, via
  `skills/api_skills.py`.
- **Validation agent** — deterministic comparison of actual vs. expected
  data, via `skills/validation_skills.py`. Documented as the future home for
  "does this look right" LLM reasoning, not implemented as such yet.
- **Reporting agent** — wraps `framework/reporting` to record a run's outcome
  into the existing report artifacts.
- **Logging agent** — wraps `framework/reporting/logger.py` for structured
  step logs.

## Interface

```python
@dataclass
class AgentResult:
    success: bool
    output: Any
    steps_taken: int
    metadata: dict  # cost, tokens, duration, etc.

class BaseAgent(ABC):
    role: str
    async def run(self, task: str, **kwargs) -> AgentResult: ...
```

## Data flow

```
orchestrator.py run <role> --goal "..."
   → resolve agent by role, load constitution + declared skills
   → agent.run(task) executes (LLM call for the UI agent, plain code for the rest)
   → returns AgentResult(success, output, steps_taken, metadata)
   → orchestrator calls logging_agent.run(...) then reporting_agent.run(...)
   → orchestrator computes the final pass/fail itself from real state
     (never trusts an agent's self-report of success)
   → exits 0/1
```

No agent calls another agent directly in this MVP — the orchestrator is the
only thing that sequences them. Real inter-agent handoff (e.g. UI agent
passing state straight to validation agent) is left for a future iteration
once this shape is proven.

## Error handling

- **UI agent**: LLM/browser errors and `MAX_STEPS` overruns are caught and
  returned as `AgentResult(success=False, ...)` — never raised past the
  orchestrator boundary, since a flaky LLM call shouldn't crash a run.
- **Deterministic agents**: exceptions propagate normally, matching today's
  style — real bugs stay visible. The orchestrator catches at the top level
  and routes the failure through `logging_agent` before exiting non-zero.
- **Safety limits**: `MAX_STEPS` and a per-run cost ceiling are documented in
  `constitution/safety_limits.md` and enforced as real constants in
  `ui_automation_agent.py`, carrying over the values `agentic-poc` already
  validated.

## Testing & integration

Fully additive — `pytest.ini`, the deterministic suite, and how the suite is
run today are all untouched.

- `agents/tests/` holds normal pytest unit tests for the four deterministic
  agents — no LLM calls, runs in every normal `pytest` invocation.
- The UI agent gets a manual/opt-in test only, marked (e.g.
  `@pytest.mark.llm_agent`) and excluded from default `pytest` runs, since it
  costs real API usage and is non-deterministic — same reasoning
  `agentic-poc`'s README already documents.

## Migrating agentic-poc

`agentic-poc/`'s proven logic — its `browser-use` + Anthropic wiring, and its
`MAX_STEPS`/cost tracking from `config.py` — is folded into
`agents/ui_automation_agent.py` and `skills/browser_skills.py`. The
standalone `agentic-poc/` folder is then deleted; the new structure
supersedes it as the graduated version rather than existing alongside it.

## Out of scope for this MVP

- Real LLM calls inside the API execution, validation, reporting, or logging
  agents (each is documented as LLM-ready, not built that way yet).
- Direct agent-to-agent handoff/messaging beyond the orchestrator's fixed
  logging → reporting sequence.
- Any change to `framework/`, `products/parabank/`, or `pytest.ini`'s
  existing testpaths.
