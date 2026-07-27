from framework.config.base_config import HEADLESS, TIMEOUT, get_base_url

# ParaBank demo site — override via env var if you point at a local/staging instance
BASE_URL = get_base_url("PARABANK_BASE_URL", "https://parabank.parasoft.com/parabank")
