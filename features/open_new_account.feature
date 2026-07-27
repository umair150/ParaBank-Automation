Feature: Open New Account
  As a logged-in ParaBank customer
  I want to open new Checking and Savings accounts
  So that I can manage multiple accounts under my profile

  Scenarios run in a different order than the original test file: the
  single-account precondition (no From Account selection) must run
  first, before any other scenario in this feature adds more accounts
  to the shared user created in Registration.

  @sanity @regression
  Scenario: Open a new account without selecting a From Account
    Given the user is logged in
    And the user has exactly one existing account
    When the user opens a new Savings account without choosing a From Account
    Then the From Account dropdown had exactly one option for this single-account user
    And the account is opened successfully

  @smoke @sanity @regression
  Scenario: Open a new Checking account with sufficient funds
    Given the user is logged in
    When the user opens a new Checking account funded from their existing Checking account
    Then the account is opened successfully
    And a numeric new account number is returned

  @sanity @regression
  Scenario: Open a new Savings account
    Given the user is logged in
    When the user opens a new Savings account funded from their existing Checking account
    Then the account is opened successfully
    And a numeric new account number is returned
    And the new Savings account is stored for use in later scenarios

  @regression
  Scenario: Open a new account with insufficient funds in the source account
    Given the user is logged in
    When the user transfers an amount exceeding the balance out of their Checking account
    And the user opens a new Checking account funded from the now-negative Checking account
    Then the account is opened successfully
    And a numeric new account number is returned

  @sanity @regression
  Scenario: Open new account and verify it appears in Accounts Overview
    Given the user is logged in
    When the user opens a new Savings account funded from their existing Checking account
    And the user views Accounts Overview
    Then the new account number is listed among the user's accounts

  @regression
  Scenario: Cancel without submitting creates no account
    Given the user is logged in
    And the user notes the current list of account numbers
    When the user selects the Savings account type but navigates to Accounts Overview instead of submitting
    Then the list of account numbers is unchanged
