# Constitution

This folder defines the rules every agent under `agents/` must follow. It
is loaded at agent construction time via
`agents.base_agent.load_constitution(*filenames)`, which reads and
concatenates the named files — LLM-driven agents fold that text into their
system prompt via `extend_system_message`; deterministic agents treat it as
documentation for now.

To add a new rule: add it to the most relevant existing file, or create a
new `.md` file here and reference its filename wherever an agent needs to
load it.
