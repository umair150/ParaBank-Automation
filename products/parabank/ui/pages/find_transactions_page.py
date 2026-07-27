from framework.reporting.reporter import log_step
from products.parabank.ui.pages.parabank_base_page import ParaBankBasePage


class FindTransactionsPage(ParaBankBasePage):
    """Find Transactions page (findtrans.htm).

    Four independent search modes, each with its own submit button,
    all writing into the same #resultContainer/#transactionTable (or
    #errorContainer on a genuine server error). Selectors confirmed
    against the live page's rendered HTML. Unlike Open New Account's
    #fromAccountId, #accountId here is server-rendered on load, not
    populated by an async call afterward — so no dropdown-populate
    race applies to this page.

    KNOWN FLAKINESS: the shared ParaBank demo backend occasionally has
    read-after-write lag right after a transaction is created (e.g.
    querying immediately after a Transfer/Bill Pay/Open New Account
    action), or intermittently returns a bare empty body instead of
    `[]` for a genuine no-match. Either way the page's own
    displayTransactions() does `!Array.isArray(x) ? [x] : x` and then
    `.forEach(...)`, so a non-array response renders as ONE garbage row
    (id/description "undefined", date "NaN-NaN-NaN") instead of zero
    real rows. get_transactions_after() below retries once to work
    around this; confirmed live that a retry resolves it.
    """

    def __init__(self, page):
        super().__init__(page)
        self.account_select = page.locator("#accountId")
        self.transaction_id_input = page.locator("#transactionId")
        self.transaction_id_error = page.locator("#transactionIdError")
        self.find_by_id_button = page.locator("#findById")
        self.date_input = page.locator("#transactionDate")
        self.date_error = page.locator("#transactionDateError")
        self.find_by_date_button = page.locator("#findByDate")
        self.from_date_input = page.locator("#fromDate")
        self.to_date_input = page.locator("#toDate")
        self.date_range_error = page.locator("#dateRangeError")
        self.find_by_date_range_button = page.locator("#findByDateRange")
        self.amount_input = page.locator("#amount")
        self.find_by_amount_button = page.locator("#findByAmount")
        self.result_container = page.locator("#resultContainer")
        self.error_container = page.locator("#errorContainer")
        self.transaction_rows = page.locator("#transactionBody tr")
        self.transaction_links = page.locator("#transactionBody a")

    def open(self):
        self.goto("/findtrans.htm")
        return self

    def select_account(self, account_id: str):
        log_step(f"Select account '{account_id}'")
        self.account_select.select_option(account_id)

    def find_by_transaction_id(self, transaction_id: str):
        log_step(f"Search transactions by ID '{transaction_id}'")
        self.fill(self.transaction_id_input, transaction_id)
        self.click(self.find_by_id_button)

    def find_by_date(self, date: str):
        """date: 'MM-DD-YYYY'."""
        log_step(f"Search transactions by date '{date}'")
        self.fill(self.date_input, date)
        self.click(self.find_by_date_button)

    def find_by_amount(self, amount: str):
        log_step(f"Search transactions by amount '{amount}'")
        self.fill(self.amount_input, amount)
        self.click(self.find_by_amount_button)

    def find_by_date_range(self, from_date: str, to_date: str):
        """dates: 'MM-DD-YYYY'."""
        log_step(f"Search transactions by date range '{from_date}' to '{to_date}'")
        self.fill(self.from_date_input, from_date)
        self.fill(self.to_date_input, to_date)
        self.click(self.find_by_date_range_button)

    def wait_for_response(self, timeout: int = 10000):
        """#resultContainer and #errorContainer both start hidden;
        exactly one becomes visible once the underlying AJAX call
        settles. Wait for that instead of a fixed sleep.
        """
        self.page.wait_for_function(
            "document.querySelector('#resultContainer').style.display !== 'none' "
            "|| document.querySelector('#errorContainer').style.display !== 'none'",
            timeout=timeout,
        )

    def get_transaction_count(self) -> int:
        return self.transaction_rows.count()

    def get_transaction_ids(self) -> list:
        hrefs = self.transaction_links.evaluate_all(
            "els => els.map(e => e.getAttribute('href'))"
        )
        return [href.split("id=")[-1] for href in hrefs]

    def get_transactions(self) -> list:
        """Returns each result row's actual displayed content, in
        table order: [{id, date, description, debit, credit}, ...].
        Table columns are Date | Transaction | Debit (-) | Credit (+),
        confirmed against the live #transactionBody markup.
        """
        ids = self.get_transaction_ids()
        rows = []
        for i in range(self.transaction_rows.count()):
            cells = self.transaction_rows.nth(i).locator("td").all_inner_texts()
            rows.append({
                "id": ids[i],
                "date": cells[0],
                "description": cells[1],
                "debit": cells[2],
                "credit": cells[3],
            })
        return rows

    def get_transactions_after(self, search_action, timeout: int = 10000) -> list:
        """Runs `search_action` (e.g. `lambda: self.find_by_amount('50')`),
        waits for the response, and returns parsed transactions —
        retrying the search once if the result looks like the phantom
        -row rendering defect described in this class's docstring
        (id == 'undefined') rather than a genuine result.
        """
        search_action()
        self.wait_for_response(timeout=timeout)
        transactions = self.get_transactions()
        if any(t["id"] == "undefined" for t in transactions):
            search_action()
            self.wait_for_response(timeout=timeout)
            transactions = self.get_transactions()
        return transactions

    def is_error_shown(self) -> bool:
        return self.is_visible(self.error_container)

    def get_transaction_id_error(self) -> str:
        return self.get_text(self.transaction_id_error)

    def get_date_error(self) -> str:
        return self.get_text(self.date_error)
