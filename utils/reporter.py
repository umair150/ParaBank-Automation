"""Per-test step log used to build the HTML report.

Tests run single-threaded against one shared browser/page (see
conftest.py), so a simple module-level list is enough to hold "what
happened during this test" — no thread-locals/contextvars needed.
"""

_steps = []


def log_step(message: str) -> None:
    _steps.append(message)


def get_steps() -> list:
    return list(_steps)


def clear_steps() -> None:
    _steps.clear()
