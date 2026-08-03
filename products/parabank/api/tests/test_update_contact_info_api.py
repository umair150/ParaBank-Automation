import pytest


async def test_update_customer_changes_the_stored_profile(parabank_api, registered_customer):
    response = await parabank_api.update_customer(registered_customer["id"], {
        "first_name": "Api",
        "last_name": "Updated",
        "address": "456 New Street",
        "city": "Newtown",
        "state": "NY",
        "zip_code": "10001",
        "phone": "5559990000",
        "ssn": registered_customer["ssn"],
        "username": registered_customer["username"],
        "password": registered_customer["password"],
    })

    match response.status_code:
        case 200:
            assert "Successfully updated" in response.text
            updated = (await parabank_api.get_customer(registered_customer["id"])).json()
            assert updated["lastName"] == "Updated"
            assert updated["address"]["street"] == "456 New Street"
            assert updated["address"]["city"] == "Newtown"
            assert updated["phoneNumber"] == "5559990000"
        case other:
            pytest.fail(f"Expected 200 updating customer profile, got {other}: {response.text[:300]}")
