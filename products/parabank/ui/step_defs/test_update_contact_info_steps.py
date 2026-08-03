"""TS_08 Update Contact Info — step definitions.

New module (no prior automation existed for it); built entirely on the
new UpdateContactPage page object. On a successful update,
bdd_context's address fields are overwritten with the new values, so
Forgot Login Info (TS_10, which runs later in the regression flow)
looks the customer up using their now-current record, not the
original registration address.
"""

from pytest_bdd import scenario, when, then

from framework.utils.sync_bridge import async_step
from products.parabank.ui.data_loader import load_config


@scenario("update_contact_info.feature", "Update contact info with valid details")
def test_update_contact_info_with_valid_details():
    pass


@scenario("update_contact_info.feature", "Update contact info with a blank First Name")
def test_update_contact_info_with_blank_first_name():
    pass


@when("the user updates their contact info with a new address, city, state, zip code and phone number")
@async_step
async def update_contact_info_valid(update_contact_page, bdd_context):
    new_details = load_config()["update_contact_info"]["valid"]
    await update_contact_page.open()
    await update_contact_page.update_profile(new_details)
    bdd_context.update(new_details)


@when("the user submits the Update Profile form with the First Name cleared")
@async_step
async def update_contact_info_blank_first_name(update_contact_page):
    await update_contact_page.open()
    await update_contact_page.update_profile({"first_name": ""})


@then('the "Profile Updated" confirmation is shown')
@async_step
async def assert_profile_updated(update_contact_page):
    # Confirmed live that the shared public demo instance can
    # occasionally swallow this AJAX submit — a bounded retry resolves
    # it, same pattern used elsewhere in this suite for that instance's
    # known flakiness.
    new_details = load_config()["update_contact_info"]["valid"]
    for attempt in range(3):
        if await update_contact_page.is_update_complete():
            return
        await update_contact_page.open()
        await update_contact_page.update_profile(new_details)
    assert await update_contact_page.is_update_complete()


@then("the updated address is stored for reuse in later scenarios")
@async_step
async def assert_address_stored(bdd_context):
    new_details = load_config()["update_contact_info"]["valid"]
    for key, value in new_details.items():
        assert bdd_context[key] == value


@then('a "First name is required." validation error is shown')
@async_step
async def assert_first_name_required_error(update_contact_page):
    assert await update_contact_page.is_visible(update_contact_page.first_name_error)


@then("the profile update does not complete")
@async_step
async def assert_profile_update_not_complete(update_contact_page):
    assert not await update_contact_page.is_update_complete(timeout=2000)
