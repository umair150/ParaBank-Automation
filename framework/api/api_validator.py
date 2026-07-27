import jsonschema
from requests import Response


def assert_status(response: Response, expected_status: int) -> None:
    assert response.status_code == expected_status, (
        f"Expected status {expected_status}, got {response.status_code}: {response.text[:300]}"
    )


def assert_json_contains(response: Response, expected_subset: dict) -> None:
    body = response.json()
    for key, value in expected_subset.items():
        assert key in body, f"Expected key '{key}' in response body: {body}"
        assert body[key] == value, f"Expected {key}={value!r}, got {body[key]!r}"


def assert_matches_schema(response: Response, schema: dict) -> None:
    jsonschema.validate(instance=response.json(), schema=schema)
