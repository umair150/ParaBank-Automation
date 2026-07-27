import os

HEADLESS = os.getenv("HEADLESS", "true").lower() == "true"

# Default Playwright action/navigation timeout, in ms
TIMEOUT = int(os.getenv("PLAYWRIGHT_TIMEOUT", "10000"))


def get_base_url(env_var: str, default: str) -> str:
    """Reads a product's base URL from its own env var, e.g.
    get_base_url("PARABANK_BASE_URL", "https://parabank.parasoft.com/parabank").
    Each product owns its own env var name so multiple products' base
    URLs can be overridden independently.
    """
    return os.getenv(env_var, default)
