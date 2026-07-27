import os

# ParaBank demo site — override via env var if you point at a local/staging instance
BASE_URL = os.getenv("PARABANK_BASE_URL", "https://parabank.parasoft.com/parabank")

HEADLESS = os.getenv("HEADLESS", "true").lower() == "true"

# Default Playwright action/navigation timeout, in ms
TIMEOUT = int(os.getenv("PLAYWRIGHT_TIMEOUT", "10000"))