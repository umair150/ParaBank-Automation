Feature: Bill Pay
  As a logged-in ParaBank customer
  I want to pay bills from my Checking account
  So that I can send payments to external payees

  @smoke @sanity @regression
  Scenario: Pay a bill with all valid payee details
    Given the user is logged in
    When the user pays a bill to "Electric Co" for "50" from their Checking account
    Then the bill payment completes successfully
    And the payment confirmation shows the payee and amount

  @regression
  Scenario: Bill Pay with a blank Payee Name
    Given the user is logged in
    When the user attempts to pay a bill with a blank Payee Name
    Then a "Payee name is required." validation error is shown
    And the bill payment does not complete

  @regression
  Scenario: Bill Pay with mismatched Account Number and Confirm Account Number
    Given the user is logged in
    When the user attempts to pay a bill with mismatched Account Number and Confirm Account Number
    Then an account-number-mismatch validation error is shown
    And the bill payment does not complete

  @regression
  Scenario Outline: Bill Pay incorrectly accepts an invalid amount
    Given the user is logged in
    When the user pays a bill to "Electric Co" for "<amount>" from their Checking account
    Then the bill payment should be rejected

    Examples:
      | iteration | amount | description                        |
      | DV_1      | 999999 | amount exceeding available balance |
      | DV_2      | -20    | negative amount                    |
      | DV_3      | 0      | zero amount                        |

  @regression
  Scenario: Bill Pay with a non-numeric Account Number
    Given the user is logged in
    When the user attempts to pay a bill with a non-numeric Account Number
    Then an account-number-invalid validation error is shown
    And the bill payment does not complete

  @sanity @regression
  Scenario: Bill Pay with non-numeric Zip Code and Phone Number
    Given the user is logged in
    When the user pays a bill with a non-numeric Zip Code and Phone Number
    Then the bill payment completes successfully

  @regression
  Scenario: Bill Pay with special characters/XSS in Payee Name
    Given the user is logged in
    When the user attempts to pay a bill with an XSS payload in the Payee Name
    Then the payload is blocked with a generic error banner
    And the bill payment does not complete

  @sanity @regression
  Scenario: A completed bill payment is reflected in account activity
    Given the user is logged in
    When the user pays a bill to "Acme Corp" for "42" from their Checking account
    And the user searches Find Transactions on their Checking account for amount "42"
    Then the account activity shows a "Bill Payment to Acme Corp" debit of "$42.00"
