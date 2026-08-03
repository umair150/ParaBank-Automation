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

    async def open(self):
        await self.goto("/findtrans.htm")
        return self

    async def select_account(self, account_id: str):
        log_step(f"Select account '{account_id}'")
        await self.account_select.select_option(account_id)

    async def find_by_transaction_id(self, transaction_id: str):
        log_step(f"Search transactions by ID '{transaction_id}'")
        await self.fill(self.transaction_id_input, transaction_id)
        await self.click(self.find_by_id_button)

    async def find_by_date(self, date: str):
        """date: 'MM-DD-YYYY'."""
        log_step(f"Search transactions by date '{date}'")
        await self.fill(self.date_input, date)
        await self.click(self.find_by_date_button)

    async def find_by_amount(self, amount: str):
        log_step(f"Search transactions by amount '{amount}'")
        await self.fill(self.amount_input, amount)
        await self.click(self.find_by_amount_button)

    async def find_by_date_range(self, from_date: str, to_date: str):
        """dates: 'MM-DD-YYYY'."""
        log_step(f"Search transactions by date range '{from_date}' to '{to_date}'")
        await self.fill(self.from_date_input, from_date)
        await self.fill(self.to_date_input, to_date)
        await self.click(self.find_by_date_range_button)

    async def wait_for_response(self, timeout: int = 10000):
        """#resultContainer and #errorContainer both start hidden;
        exactly one becomes visible once the underlying AJAX call
        settles. Wait for that instead of a fixed sleep.
        """
        await self.page.wait_for_function(
            "document.querySelector('#resultContainer').style.display !== 'none' "
            "|| document.querySelector('#errorContainer').style.display !== 'none'",
            timeout=timeout,
        )

    async def get_transaction_count(self) -> int:
        return await self.transaction_rows.count()

    async def get_transaction_ids(self) -> list:
        hrefs = await self.transaction_links.evaluate_all(
            "els => els.map(e => e.getAttribute('href'))"
        )
        return [href.split("id=")[-1] for href in hrefs]

    async def get_transactions(self) -> list:
        """Returns each result row's actual displayed content, in
        table order: [{id, date, description, debit, credit}, ...].
        Table columns are Date | Transaction | Debit (-) | Credit (+),
        confirmed against the live #transactionBody markup.
        """
        ids = await self.get_transaction_ids()
        rows = []
        count = await self.transaction_rows.count()
        for i in range(count):
            cells = await self.transaction_rows.nth(i).locator("td").all_inner_texts()
            rows.append({
                "id": ids[i],
                "date": cells[0],
                "description": cells[1],
                "debit": cells[2],
                "credit": cells[3],
            })
        return rows

    async def _run_search_action(self, search_action):
        result = search_action()
        if hasattr(result, "__await__"):
            await result

    async def get_transactions_after(self, search_action, timeout: int = 10000, account_id: str = None) -> list:
        """Runs `search_action` (e.g. `lambda: self.find_by_amount('50')`),
        waits for the response, and returns parsed transactions —
        retrying the search once if the result looks like the phantom
        -row rendering defect described in this class's docstring
        (id == 'undefined') rather than a genuine result.

        `search_action` may be sync or async — awaited if it returns a
        coroutine, called plainly otherwise, so callers can pass either
        a plain lambda or an async page-object method.

        `account_id`: pass this if the caller already called
        select_account() before this method — the retry reopens the
        page (findtrans.htm's own JS hides the search form as soon as
        ANY search resolves, confirmed live, so re-running
        search_action() in place without reopening just times out
        trying to fill an already-hidden field), which resets the
        account dropdown to its default; without re-selecting it here
        too, the retried search runs against the wrong account.
        """
        await self._run_search_action(search_action)
        await self.wait_for_response(timeout=timeout)
        transactions = await self.get_transactions()
        if any(t["id"] == "undefined" for t in transactions):
            await self.open()
            if account_id:
                await self.select_account(account_id)
            await self._run_search_action(search_action)
            await self.wait_for_response(timeout=timeout)
            transactions = await self.get_transactions()
        return transactions

    async def is_error_shown(self) -> bool:
        return await self.is_visible(self.error_container)

    async def get_transaction_id_error(self) -> str:
        return await self.get_text(self.transaction_id_error)

    async def get_date_error(self) -> str:
        return await self.get_text(self.date_error)
