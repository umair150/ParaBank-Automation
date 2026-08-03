"""Fixtures for the UI<->API cross-validation suite.

This is the one place in the test suite where a single test drives
the browser AND calls the REST API directly, to prove the two agree
on backend state rather than just each independently reporting
success. Rather than duplicating ParaBank's existing page-object and
API-client fixtures, this re-exports them from products/parabank/ui
and products/parabank/api's own conftest modules — a standard pytest
pattern (a fixture is just a function pytest recognizes by name in
any conftest.py on the path to a test, regardless of which module it
was originally defined in).
"""

from products.parabank.api.conftest import parabank_api  # noqa: F401
from products.parabank.ui.conftest import (  # noqa: F401
    bill_pay_page,
    contact_page,
    dashboard_page,
    find_transactions_page,
    forgot_login_page,
    funded_user_two_accounts,
    funded_user_with_known_transaction,
    logged_in_user,
    login_page,
    open_new_account_page,
    register_page,
    registered_user,
    request_loan_page,
    transfer_page,
    update_contact_page,
)
