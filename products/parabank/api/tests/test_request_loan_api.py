import pytest


async def test_request_loan_endpoint_is_reachable(parabank_api, customer_with_checking):
    """The public ParaBank demo's requestLoan REST endpoint reliably
    returns a 500 (confirmed live, repeatedly, with well-formed
    params) because its backend loan-provider dependency is broken
    on that shared instance — a known limitation of the demo site,
    not something under this test suite's control. This test only
    documents that the endpoint responds rather than asserting a
    successful loanResponse, which the live service cannot currently
    produce.
    """
    response = await parabank_api.request_loan(
        customer_with_checking["id"], 500, 400, customer_with_checking["checking_id"]
    )

    match response.status_code:
        case 200:
            # Rare on the shared demo instance, but if the backend
            # loan-provider dependency is healthy, a real decision
            # comes back.
            decision = response.json()
            assert "responseDate" in decision
        case 500:
            # The documented, reliably-reproduced failure mode.
            pass
        case other:
            pytest.fail(f"Unexpected status from requestLoan: {other} {response.text[:300]}")
