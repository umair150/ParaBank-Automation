Feature: Update Contact Info
  As a logged-in ParaBank customer
  I want to update my address and phone number
  So that ParaBank has my current contact details on file

  No dedicated automation existed for this module before this BDD
  layer — the scenarios below are new, built on the new
  UpdateContactPage page object, mirroring the rigor of the rest of
  this suite (one valid case, one required-field validation case).

  @smoke @sanity @regression
  Scenario: Update contact info with valid details
    Given the user is logged in
    When the user updates their contact info with a new address, city, state, zip code and phone number
    Then the "Profile Updated" confirmation is shown
    And the updated address is stored for reuse in later scenarios

  @regression
  Scenario: Update contact info with a blank First Name
    Given the user is logged in
    When the user submits the Update Profile form with the First Name cleared
    Then a "First name is required." validation error is shown
    And the profile update does not complete
