Feature: Login
  As a registered ParaBank customer
  I want to log in with my username and password
  So that I can access my accounts

  The incorrect-password scenario runs before the valid-credentials one
  on purpose: the session is still anonymous at this point (Registration
  logged out at the end of its own feature), and the valid-credentials
  scenario is the one that must end up logged in, since every later
  scenario in the regression flow reuses that same session. Because of
  the very bug TC-026 documents, the "rejected" login with an incorrect
  password actually succeeds. Since the assertion that catches this is
  expected to fail (that's what makes it xfail), a step-defs-level
  fixture teardown handles the logout instead of a trailing Gherkin
  step, which would never run once that assertion fails partway
  through the scenario; see test_login_steps.py for details.

  @regression
  Scenario: Login with an incorrect password
    Given the user is on the Login page
    When the user logs in with the registered username and an incorrect password
    Then the login is rejected
    And an error message is displayed

  @smoke @sanity @regression
  Scenario: Login with valid credentials
    Given the user is on the Login page
    When the user logs in with the stored username and password from Registration
    Then the user is redirected to Accounts Overview
    And the session stays logged in for the remaining regression scenarios
