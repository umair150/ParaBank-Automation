# Safety Limits

- `MAX_STEPS = 15` — the UI automation agent is stopped after 15 actions
  even if it has not reached its goal. This value is carried over from
  `agentic-poc`, where it was validated live against the ParaBank demo.
- Every UI automation agent run reports its token usage and an estimated
  USD cost in `AgentResult.metadata` — never run silently with cost
  untracked.
- API-calling agents must go through `framework.api.api_client.ApiClient`,
  which enforces `min_interval`/`max_concurrent` throttling process-wide —
  never call `httpx` directly against the ParaBank demo.
