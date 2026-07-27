Feature: Forgot Login Info
  As a ParaBank customer who has forgotten their login details
  I want to look up my username and password using my identity details
  So that I can log back in without contacting support

  No dedicated automation existed for this module before this BDD
  layer — these scenarios are new, built on the new ForgotLoginPage
  page object. The valid case deliberately reuses the SAME
  dynamically generated identity from Registration (updated in place
  by the Update Contact Info scenario, since ParaBank's lookup matches
  against the customer's current record) — never a hardcoded identity.
  The negative case runs first: a successful lookup auto-logs the user
  back in, and running it last keeps that final, logged-in state
  correct for the rest of the regression flow.

  @regression
  Scenario: Recover login info with details that do not match any customer
    Given the user is logged out
    When the user looks up login info using details that match no customer
    Then a "The customer information provided could not be found." error is shown

  @smoke @sanity @regression
  Scenario: Recover login info with valid identity details
    Given the user is logged out
    When the user looks up their login info using their current registered identity
    Then the login info is located successfully
    And the located username matches the one generated at Registration
