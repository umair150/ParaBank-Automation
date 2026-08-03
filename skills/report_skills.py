import json
from datetime import datetime, timezone
from pathlib import Path

AGENT_REPORT_PATH = Path("reports/agent_runs.jsonl")


def append_run_record(
    role: str,
    task: str,
    success: bool,
    steps_taken: int,
    metadata: dict,
    report_path: Path = AGENT_REPORT_PATH,
) -> None:
    """Appends one JSON line describing an agent run to `report_path`,
    creating its parent directory if needed. Never truncates existing
    content."""
    report_path.parent.mkdir(parents=True, exist_ok=True)
    record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "role": role,
        "task": task,
        "success": success,
        "steps_taken": steps_taken,
        "metadata": metadata,
    }
    with report_path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record) + "\n")
