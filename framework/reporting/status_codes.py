"""Generic HTTP status-code reference used to build the "Possible
Outcomes & Interpretation" table in the HTML report for API tests.
Deliberately operation-agnostic (no per-endpoint wording) — see
framework/reporting/html_report.py for how this is rendered and
framework/api/api_client.py for how observed codes are captured.
"""

_REFERENCE = {
    200: "Request processed successfully.",
    201: "Resource created successfully — typical for a POST that creates something new.",
    204: "Action executed successfully with no response body — typical for delete/update endpoints.",
    400: "Well-formed request rejected by server-side validation — check the request payload/business rules.",
    401: "Authentication missing or invalid — session or token may have expired.",
    403: "Authenticated but not authorized to perform this action.",
    404: "Requested resource does not exist — check the id/path used.",
    409: "Conflict with the current resource state — e.g. duplicate creation or concurrent modification.",
    422: "Request understood but semantically invalid — check field values against business constraints.",
    429: "Rate-limited by the server or CDN before reaching the app — not an application defect.",
    500: "Unhandled server-side failure on this request — worth investigating as a possible defect.",
    502: "Upstream gateway error — an infrastructure issue, not an application bug.",
    503: "Service temporarily unavailable — infrastructure overload; retry after cooldown.",
}

_INFRA_NOISE_CODES = {429, 502, 503}


def meaning_for(code: int) -> str:
    return _REFERENCE.get(code, "Status code returned by the server (outside the standard reference set).")


def verdict_for(code: int) -> str:
    if code in _INFRA_NOISE_CODES:
        return "NOT A REAL RESULT"
    if 200 <= code < 300:
        return "EXPECTED"
    return "UNEXPECTED"


def reference_codes(observed_codes) -> list:
    """All codes worth showing a row for: the standard reference set
    plus anything actually observed, so an out-of-reference code still
    gets a row instead of silently vanishing."""
    return sorted(set(_REFERENCE) | set(observed_codes))
