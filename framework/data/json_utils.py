import json
from pathlib import Path


def load_json(path) -> dict:
    with open(Path(path), encoding="utf-8") as f:
        return json.load(f)


def save_json(path, data) -> None:
    with open(Path(path), "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
