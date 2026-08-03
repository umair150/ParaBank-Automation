from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

CONSTITUTION_DIR = Path(__file__).resolve().parent.parent / "constitution"


@dataclass
class AgentResult:
    success: bool
    output: Any
    steps_taken: int
    metadata: dict = field(default_factory=dict)


class BaseAgent(ABC):
    role: str

    @abstractmethod
    async def run(self, task: str, **kwargs) -> AgentResult:
        ...


def load_constitution(*filenames: str) -> str:
    """Reads and concatenates constitution markdown files, in the given
    order, for folding into an LLM agent's system prompt."""
    sections = [(CONSTITUTION_DIR / name).read_text(encoding="utf-8") for name in filenames]
    return "\n\n---\n\n".join(sections)
