Feature: Request Loan
  As a logged-in ParaBank customer
  I want to apply for a loan
  So that I can borrow funds against one of my accounts

  No dedicated automation existed for this module before this BDD
  layer — this scenario is new, built on the new RequestLoanPage page
  object. The outcome (Approved/Denied) genuinely depends on the
  account's live balance, which by this point in the regression run
  has been affected by the earlier Transfer Funds and Bill Pay bug
  scenarios — so this deliberately asserts that a decision was
  reached, without asserting which one, to stay reliable regardless of
  run history.

  @smoke @sanity @regression
  Scenario: Apply for a loan with valid details
    Given the user is logged in
    When the user applies for a loan funded from their Checking account
    Then the "Loan Request Processed" result is shown
    And a loan decision of Approved or Denied is displayed
