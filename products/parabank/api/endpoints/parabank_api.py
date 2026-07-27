from requests import Response

from framework.api.api_client import ApiClient


class ParaBankApi:
    """ParaBank REST + registration calls, built on the generic
    framework.api.api_client.ApiClient — the product-specific piece
    of the API layer."""

    def __init__(self, base_url: str):
        self.client = ApiClient(base_url, headers={"Accept": "application/json"})

    def register_customer(self, data: dict) -> Response:
        """Registers a new customer the same way the UI's register.htm
        form does. ParaBank's REST API has no customer-creation
        endpoint of its own — only read/query, login, and
        createAccount (confirmed live: POST /services/bank/customers
        -> 404 Not Found) — so this is the only way to get a real
        customer without a browser.

        `data` keys: first_name, last_name, address, city, state,
        zip_code, phone, ssn, username, password.

        A GET to register.htm first is required to prime a session
        cookie — posting cold returns a 500 (Spring form binding
        expects a session-scoped form-backing object).
        """
        self.client.get("/register.htm")
        return self.client.post("/register.htm", data={
            "customer.firstName": data["first_name"],
            "customer.lastName": data["last_name"],
            "customer.address.street": data["address"],
            "customer.address.city": data["city"],
            "customer.address.state": data["state"],
            "customer.address.zipCode": data["zip_code"],
            "customer.phoneNumber": data["phone"],
            "customer.ssn": data["ssn"],
            "customer.username": data["username"],
            "customer.password": data["password"],
            "repeatedPassword": data["password"],
        })

    def login(self, username: str, password: str) -> Response:
        return self.client.get(f"/services/bank/login/{username}/{password}")

    def get_customer_accounts(self, customer_id) -> Response:
        return self.client.get(f"/services/bank/customers/{customer_id}/accounts")
