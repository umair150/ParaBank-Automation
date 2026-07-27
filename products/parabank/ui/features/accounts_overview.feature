Feature: Accounts Overview
  As a logged-in ParaBank customer
  I want to view my Accounts Overview page
  So that I can see every account that has been opened under my profile

  There is no dedicated Accounts Overview module in the original test
  suite (its behavior was only ever exercised indirectly, via
  dashboard_page, inside the Open New Account tests) — this scenario
  is new, built entirely on the existing DashboardPage page object, to
  give this module its own explicit coverage per the required
  regression flow.

  @smoke @sanity @regression
  Scenario: Accounts Overview lists every account opened so far
    Given the user is logged in
    When the user views Accounts Overview
    Then the Checking and Savings account numbers from earlier scenarios are both listed
    And the Accounts Overview page is confirmed loaded
