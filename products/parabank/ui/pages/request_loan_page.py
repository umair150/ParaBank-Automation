from framework.reporting.reporter import log_step
from products.parabank.ui.pages.parabank_base_page import ParaBankBasePage


class RequestLoanPage(ParaBankBasePage):
    """Loan Request page (requestloan.htm).

    Selectors confirmed against the live rendered markup and inline
    script. Submit is `type="button"`, firing an AJAX POST to
    services_proxy/bank/requestLoan; the response's `approved` flag
    drives which of #loanRequestApproved / #loanRequestDenied is shown
    inside the shared #requestLoanResult panel (#requestLoanError on a
    genuine server error) — same start-hidden/exactly-one-shown pattern
    used across the other AJAX-driven pages in this suite.
    """

    def __init__(self, page):
        super().__init__(page)
        self.amount_input = page.locator("#amount")
        self.down_payment_input = page.locator("#downPayment")
        self.from_account_select = page.locator("#fromAccountId")
        self.apply_button = page.get_by_role("button", name="Apply Now")

        self.result_container = page.locator("#requestLoanResult")
        self.error_container = page.locator("#requestLoanError")
        self.loan_status = page.locator("#loanStatus")
        self.approved_panel = page.locator("#loanRequestApproved")
        self.denied_panel = page.locator("#loanRequestDenied")
        self.new_account_link = page.locator("#newAccountId")

    def open(self):
        self.goto("/requestloan.htm")
        return self

    def request_loan(self, amount: str, down_payment: str, from_account_id: str = None) -> None:
        log_step(f"Enter loan amount '{amount}' with down payment '{down_payment}'")
        self.fill(self.amount_input, amount)
        self.fill(self.down_payment_input, down_payment)
        if from_account_id:
            log_step(f"Select From Account '{from_account_id}'")
            self.from_account_select.locator("option").first.wait_for(state="attached")
            self.from_account_select.select_option(from_account_id)
        log_step("Click Apply Now button")
        self.click(self.apply_button)

    def is_loan_processed(self, timeout: int = 10000) -> bool:
        """Waits for the 'Loan Request Processed' result panel (shown for
        both Approved and Denied outcomes — only #requestLoanError skips
        it). Returns False rather than raising if it never appears."""
        log_step("Verify 'Loan Request Processed' result")
        try:
            self.result_container.wait_for(state="visible", timeout=timeout)
            return True
        except Exception:
            return False

    def is_approved(self) -> bool:
        return self.is_visible(self.approved_panel)

    def get_new_account_number(self) -> str:
        return self.get_text(self.new_account_link)
