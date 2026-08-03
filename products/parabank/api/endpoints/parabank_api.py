from httpx import Response

from framework.api.api_client import ApiClient

# Account type codes used by createAccount, matching the UI's
# openaccount.htm <select> values (confirmed live).
ACCOUNT_TYPE_CHECKING = 0
ACCOUNT_TYPE_SAVINGS = 1


class ParaBankApi:
    """ParaBank REST + registration calls, built on the generic
    framework.api.api_client.ApiClient — the product-specific piece
    of the API layer."""

    def __init__(self, base_url: str):
        # min_interval throttles requests client-side: the public demo
        # site fronts parabank.parasoft.com with Cloudflare, which
        # returns 429s on request bursts (confirmed live — a fast test
        # suite with no delay reliably trips it within seconds).
        # max_concurrent additionally caps how many of those requests
        # may be in flight at once, so awaiting several calls
        # concurrently (e.g. via asyncio.gather) still can't burst the
        # site beyond what it tolerates.
        self.client = ApiClient(
            base_url, headers={"Accept": "application/json"}, min_interval=1.0, max_concurrent=1
        )

    async def register_customer(self, data: dict) -> Response:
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
        await self.client.get("/register.htm")
        return await self.client.post("/register.htm", data={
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

    async def login(self, username: str, password: str) -> Response:
        return await self.client.get(f"/services/bank/login/{username}/{password}")

    async def get_customer_accounts(self, customer_id) -> Response:
        return await self.client.get(f"/services/bank/customers/{customer_id}/accounts")

    async def get_account(self, account_id) -> Response:
        return await self.client.get(f"/services/bank/accounts/{account_id}")

    async def get_customer(self, customer_id) -> Response:
        return await self.client.get(f"/services/bank/customers/{customer_id}")

    async def create_account(self, customer_id, new_account_type: int, from_account_id) -> Response:
        """Opens a new account for an existing customer, funded from
        from_account_id. ParaBank debits a $100 minimum opening
        balance from from_account_id and credits it to the new
        account (confirmed live) — the API never takes an explicit
        opening amount.
        """
        return await self.client.post(
            "/services/bank/createAccount",
            params={
                "customerId": customer_id,
                "newAccountType": new_account_type,
                "fromAccountId": from_account_id,
            },
        )

    async def transfer_funds(self, from_account_id, to_account_id, amount) -> Response:
        """Note: ParaBank's transfer endpoint does not validate the
        source account's balance (confirmed live) — a transfer for
        more than the account holds still succeeds and overdraws it.
        """
        return await self.client.post(
            "/services/bank/transfer",
            params={"fromAccountId": from_account_id, "toAccountId": to_account_id, "amount": amount},
        )

    async def deposit(self, account_id, amount) -> Response:
        return await self.client.post("/services/bank/deposit", params={"accountId": account_id, "amount": amount})

    async def withdraw(self, account_id, amount) -> Response:
        """Note: like transfer_funds, withdraw is not balance-checked
        (confirmed live) — withdrawing more than the balance still
        succeeds.
        """
        return await self.client.post("/services/bank/withdraw", params={"accountId": account_id, "amount": amount})

    async def pay_bill(self, account_id, amount, payee: dict) -> Response:
        """`payee` keys: name, street, city, state, zip_code, phone,
        account_number (the payee's own account number, which for
        this demo is just an arbitrary numeric string/account id).
        """
        return await self.client.post(
            "/services/bank/billpay",
            params={"accountId": account_id, "amount": amount},
            json={
                "name": payee["name"],
                "address": {
                    "street": payee["street"],
                    "city": payee["city"],
                    "state": payee["state"],
                    "zipCode": payee["zip_code"],
                },
                "phoneNumber": payee["phone"],
                "accountNumber": payee["account_number"],
            },
        )

    async def request_loan(self, customer_id, amount, down_payment, from_account_id) -> Response:
        """Note: this REST endpoint reliably returns a 500 on the
        public ParaBank demo (its backend loan-provider dependency is
        broken there, confirmed live) — callers should not assume a
        successful loanResponse.
        """
        return await self.client.post(
            "/services/bank/requestLoan",
            params={
                "customerId": customer_id,
                "amount": amount,
                "downPayment": down_payment,
                "fromAccountId": from_account_id,
            },
        )

    async def update_customer(self, customer_id, data: dict) -> Response:
        """`data` keys: first_name, last_name, address, city, state,
        zip_code, phone, ssn, username, password — same shape as
        register_customer's dict.
        """
        return await self.client.post(
            f"/services/bank/customers/update/{customer_id}",
            params={
                "firstName": data["first_name"],
                "lastName": data["last_name"],
                "street": data["address"],
                "city": data["city"],
                "state": data["state"],
                "zipCode": data["zip_code"],
                "phoneNumber": data["phone"],
                "ssn": data["ssn"],
                "username": data["username"],
                "password": data["password"],
            },
        )

    async def get_transactions(self, account_id) -> Response:
        return await self.client.get(f"/services/bank/accounts/{account_id}/transactions")

    async def get_transaction(self, transaction_id) -> Response:
        return await self.client.get(f"/services/bank/transactions/{transaction_id}")

    async def get_transactions_by_amount(self, account_id, amount) -> Response:
        return await self.client.get(f"/services/bank/accounts/{account_id}/transactions/amount/{amount}")

    async def get_transactions_on_date(self, account_id, date: str) -> Response:
        """date format: MM-dd-yyyy (confirmed live)."""
        return await self.client.get(f"/services/bank/accounts/{account_id}/transactions/onDate/{date}")

    async def get_transactions_by_date_range(self, account_id, from_date: str, to_date: str) -> Response:
        """Dates in MM-dd-yyyy format (confirmed live)."""
        return await self.client.get(
            f"/services/bank/accounts/{account_id}/transactions/fromDate/{from_date}/toDate/{to_date}"
        )

    async def get_transactions_by_month_and_type(self, account_id, month: str, transaction_type: str) -> Response:
        """month is the full English month name (e.g. "July"), type is
        "Credit" or "Debit" (confirmed live).
        """
        return await self.client.get(
            f"/services/bank/accounts/{account_id}/transactions/month/{month}/type/{transaction_type}"
        )
