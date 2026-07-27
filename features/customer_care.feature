Feature: Customer Care
  As a ParaBank customer
  I want to send a message to Customer Care
  So that I can get support without being logged in

  This is the final module in the regression flow (Registration →
  Login → Open New Account → Accounts Overview → Fund Transfer → Bill
  Pay → Find Transactions → Update Contact Info → Request Loan →
  Forgot Login Info → Customer Care) — the shared browser session
  closes once this scenario completes. No dedicated automation existed
  for this module before this BDD layer; this scenario is new, built
  on the new ContactPage page object.

  @smoke @sanity @regression
  Scenario: Submit a Customer Care inquiry with valid details
    Given the user is on the Customer Care page
    When the user sends a Customer Care message using their registered name
    Then a "Thank you" confirmation addressed to that name is shown
