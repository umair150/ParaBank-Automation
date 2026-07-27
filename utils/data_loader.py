"""Loads the BDD suite's test data out of data/ (JSON/YAML/CSV) instead
of hardcoding it inside step definitions.
"""

import csv
import json
from pathlib import Path

import yaml

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def load_users() -> dict:
    with open(DATA_DIR / "users.json", encoding="utf-8") as f:
        return json.load(f)


def load_config() -> dict:
    with open(DATA_DIR / "config.yaml", encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_login_cases() -> list:
    with open(DATA_DIR / "login.csv", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))
