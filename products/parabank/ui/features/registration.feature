Feature: Registration
  As a prospective ParaBank customer
  I want to register for a new account
  So that I can access ParaBank's online banking services

  This is the first module in the regression flow: the credentials
  generated here (TC-001) are reused, unchanged, by every scenario
  that follows in Login, Open New Account, Fund Transfer, Bill Pay,
  Find Transactions, Update Contact Info, Request Loan and Forgot
  Login Info.

  @smoke @sanity @regression
  Scenario: Register with all valid details
    Given the user is on the Registration page
    When the user registers a new account with a freshly generated username and password
    And the generated credentials are stored for reuse in later scenarios
    Then a new account is created and the user is redirected to Accounts Overview
    And the "Welcome" heading is displayed for the new account
    And the user logs out to hand off an anonymous session to the Login scenarios

  @regression
  Scenario: Register with a blank First Name
    Given the user is on the Registration page
    When the user submits the registration form with the First Name left blank
    Then the registration is rejected
    And the user remains on the Registration page
