"""Loads the BDD suite's test data out of this product's data/
(JSON/YAML/CSV) instead of hardcoding it inside step definitions.
"""

from pathlib import Path

from framework.data.csv_utils import load_csv
from framework.data.json_utils import load_json
from framework.data.yaml_utils import load_yaml

DATA_DIR = Path(__file__).resolve().parent / "data"


def load_users() -> dict:
    return load_json(DATA_DIR / "users.json")


def load_config() -> dict:
    return load_yaml(DATA_DIR / "config.yaml")


def load_login_cases() -> list:
    return load_csv(DATA_DIR / "login.csv")
