"""Per-test step log used to build the HTML report.

Tests run single-threaded against one shared browser/page, so a simple
module-level list is enough to hold "what happened during this test" —
no thread-locals/contextvars needed.
"""

_steps = []
_status_codes = []


def log_step(message: str) -> None:
    _steps.append(message)


def get_steps() -> list:
    return list(_steps)


def record_status_code(code: int) -> None:
    _status_codes.append(code)


def get_status_codes() -> list:
    return list(_status_codes)


def clear_steps() -> None:
    _steps.clear()
    _status_codes.clear()
