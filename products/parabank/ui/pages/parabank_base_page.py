from framework.core.base_page import BasePage
from products.parabank.ui.config import BASE_URL, TIMEOUT


class ParaBankBasePage(BasePage):
    """Wires the generic framework.core.base_page.BasePage to ParaBank's
    own BASE_URL/TIMEOUT — every ParaBank page object inherits from this
    instead of the framework's BasePage directly."""

    def __init__(self, page):
        super().__init__(page, base_url=BASE_URL, timeout=TIMEOUT)
