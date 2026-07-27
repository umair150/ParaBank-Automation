"""Customer Care — step definitions.

New module (no prior automation existed for it); built entirely on the
new ContactPage page object. This is the final scenario in the
regression flow; the shared browser/context/page fixtures tear down
(browser.close()) once the whole session finishes.
"""

from pytest_bdd import scenario, given, when, then

from products.parabank.ui.data_loader import load_config


@scenario("customer_care.feature", "Submit a Customer Care inquiry with valid details")
def test_submit_customer_care_inquiry():
    pass


@given("the user is on the Customer Care page")
def open_customer_care_page(contact_page):
    contact_page.open()


@when("the user sends a Customer Care message using their registered name")
def send_customer_care_message(contact_page, bdd_context):
    details = load_config()["customer_care"]
    full_name = f"{bdd_context['first_name']} {bdd_context['last_name']}"
    contact_page.send_message({
        "name": full_name,
        "email": details["email"],
        "phone": details["phone"],
        "message": details["message"],
    })
    bdd_context["customer_care_name"] = full_name


@then('a "Thank you" confirmation addressed to that name is shown')
def assert_thank_you_confirmation(contact_page, bdd_context):
    assert contact_page.is_message_sent(bdd_context["customer_care_name"])
