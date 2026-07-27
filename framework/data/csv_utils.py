import csv
from pathlib import Path


def load_csv(path) -> list:
    with open(Path(path), encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def write_csv(path, rows: list, fieldnames: list = None) -> None:
    fieldnames = fieldnames or (list(rows[0].keys()) if rows else [])
    with open(Path(path), "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
