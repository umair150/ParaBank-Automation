Feature: Fund Transfer
  As a logged-in ParaBank customer
  I want to transfer funds between my own accounts
  So that I can move money between my Checking and Savings accounts

  @smoke @sanity @regression
  Scenario: Transfer a valid amount between own accounts
    Given the user is logged in
    When the user transfers "50" from their Checking account to their Savings account
    Then the transfer completes successfully

  @regression
  Scenario Outline: Transfer Funds incorrectly accepts an invalid amount
    Given the user is logged in
    When the user transfers "<amount>" from their Checking account to their Savings account
    Then the transfer should be rejected

    Examples:
      | iteration | amount | description                        |
      | DV_1      | 999999 | amount exceeding available balance |
      | DV_2      | -50    | negative amount                    |
