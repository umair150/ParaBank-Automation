from framework.config.base_config import get_base_url

# Same site as products/parabank/ui, but this API test layer resolves
# its own BASE_URL independently rather than importing the UI layer's
# config — the two test types shouldn't depend on each other.
BASE_URL = get_base_url("PARABANK_BASE_URL", "https://parabank.parasoft.com/parabank")
