from pathlib import Path

import yaml


def load_yaml(path) -> dict:
    with open(Path(path), encoding="utf-8") as f:
        return yaml.safe_load(f)


def save_yaml(path, data) -> None:
    with open(Path(path), "w", encoding="utf-8") as f:
        yaml.safe_dump(data, f)
