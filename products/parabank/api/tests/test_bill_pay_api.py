import pytest


async def test_pay_bill_debits_the_paying_account(parabank_api, customer_with_two_accounts):
    checking_id = customer_with_two_accounts["checking_id"]
    before = (await parabank_api.get_account(checking_id)).json()["balance"]

    response = await parabank_api.pay_bill(
        checking_id,
        15,
        payee={
            "name": "Electric Co",
            "street": "1 Main St",
            "city": "Metropolis",
            "state": "CA",
            "zip_code": "90001",
            "phone": "5559998888",
            "account_number": customer_with_two_accounts["savings_id"],
        },
    )

    match response.status_code:
        case 200:
            result = response.json()
            assert result["payeeName"] == "Electric Co"
            assert result["amount"] == 15
            assert result["accountId"] == checking_id
            after = (await parabank_api.get_account(checking_id)).json()["balance"]
            assert after == before - 15
        case other:
            pytest.fail(f"Expected 200 paying a bill, got {other}: {response.text[:300]}")
