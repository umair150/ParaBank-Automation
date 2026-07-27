Feature: Find Transactions
  As a logged-in ParaBank customer
  I want to search my transaction history
  So that I can find specific transactions by amount, ID, or date

  The known "$100.00 Funds Transfer Sent" transaction searched for below
  comes from the Open New Account scenarios earlier in the regression
  run, which each debit the Checking account exactly $100 when opening
  a further account. Because this shared session opens several
  accounts (unlike the original, isolated single-account-opening
  fixture), more than one such $100 transaction can exist by this
  point — the amount search below therefore asserts "at least one
  matching transaction", not "exactly one", while still verifying the
  transaction's own content precisely.

  @smoke @sanity @regression
  Scenario: Find Transactions by Amount
    Given the user is logged in
    When the user searches their Checking account for transactions of amount "100"
    Then at least one "Funds Transfer Sent" transaction of "$100.00" is found

  @sanity @regression
  Scenario: Find Transactions by Transaction ID
    Given the user is logged in
    And the user has located a known transaction by amount "100"
    When the user searches for that same transaction by its Transaction ID
    Then exactly one transaction matching that ID is found
    And its description is "Funds Transfer Sent" for "$100.00"

  @sanity @regression
  Scenario: Find Transactions by Date
    Given the user is logged in
    When the user searches their Checking account for transactions on today's date
    Then at least one "Funds Transfer Sent" transaction of "$100.00" is found

  @sanity @regression
  Scenario: Find Transactions by Date Range
    Given the user is logged in
    When the user searches their Checking account for transactions from today to today
    Then at least one "Funds Transfer Sent" transaction of "$100.00" is found

  @sanity @regression
  Scenario: Find Transactions by Amount with no matching transaction
    Given the user is logged in
    When the user searches their Checking account for transactions of amount "54321"
    Then no transactions are found
    And no error is shown

  @sanity @regression
  Scenario: Find Transactions by Date with no matching transaction
    Given the user is logged in
    When the user searches their Checking account for transactions on yesterday's date
    Then no transactions are found
    And no error is shown

  @regression
  Scenario: Find Transactions with a well-formed but nonexistent Transaction ID
    Given the user is logged in
    When the user searches for Transaction ID "999999999"
    Then a generic error banner is shown

  @regression
  Scenario: Find by Transaction ID with a blank ID
    Given the user is logged in
    When the user searches with a blank Transaction ID
    Then an "Invalid transaction ID" validation error is shown
    And the Transaction ID field remains visible

  @regression
  Scenario: Find by Date with a malformed date string
    Given the user is logged in
    When the user searches with the malformed date "not-a-date"
    Then an "Invalid date format" validation error is shown
    And no results panel is shown
