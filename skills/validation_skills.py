from typing import Any


def compare_expected(actual: dict[str, Any], expected: dict[str, Any]) -> tuple[bool, list[str]]:
    """Compares `actual` against `expected` key by key. Returns
    (matches, mismatches) where mismatches is one formatted string per
    key in `expected` whose value differs (or is missing) in `actual`."""
    mismatches = []
    for key, expected_value in expected.items():
        actual_value = actual.get(key, "<missing>")
        if actual_value != expected_value:
            mismatches.append(f"{key}: expected={expected_value!r} actual={actual_value!r}")
    return (len(mismatches) == 0, mismatches)
