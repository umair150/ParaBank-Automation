# Core Principles

1. **Agents never decide pass/fail.** Whether a run succeeded is always
   computed by deterministic code outside the agent — the orchestrator's
   own inspection of real state, or the validation agent's deterministic
   comparison — never by the agent's own opinion or the underlying model's
   self-report of success. This rule was validated in `agentic-poc` before
   this architecture existed and carries forward unchanged.
2. **Every I/O call is `async def` and awaited**, matching the rest of this
   repo's async conventions (see the root `README.md`'s "Async conventions"
   section).
3. **Rate limits are respected, not raced.** Any agent that talks to the
   public ParaBank demo must reuse `framework.api.api_client.ApiClient`'s
   existing rate limiting rather than issuing unthrottled requests.
4. **A deterministic agent stays deterministic until explicitly upgraded.**
   `api_execution_agent`, `validation_agent`, `reporting_agent`, and
   `logging_agent` do not make LLM calls in this version of the
   architecture. If one of them is upgraded to be LLM-driven later, that
   change must be called out in `agent_roles.md`.
