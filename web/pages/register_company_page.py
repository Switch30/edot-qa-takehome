"""
Page Objects for the 3-step "Register Company" wizard (Companies -> "+ Add Company").

Confirmed via live DOM inspection on 2026-08-21 (see base_page.py for the app-wide locator
strategy note). Step-by-step structure verified by actually walking the wizard as far as
Step 3 without submitting (no company was created during inspection).
"""
from __future__ import annotations

from playwright.sync_api import Page, expect

from .base_page import BasePage


class RegisterCompanyStep1Page(BasePage):
    """Step 1/3 - "Register Company": company profile + address."""

    def __init__(self, page: Page):
        super().__init__(page)
        self.company_name_input = page.get_by_placeholder("Input Company Name")
        self.email_input = page.get_by_placeholder("Input Email")
        self.phone_input = page.get_by_placeholder("Input Phone")
        self.street_address_input = page.get_by_placeholder("Input Address")
        self.next_button = page.get_by_role("button", name="Next")

        # NOTE: the phone-country-code flag button (left of the Phone input) has no
        # accessible name of its own (confirmed via DOM inspection - it renders only a
        # flag image, no text/aria-label) and defaults to +62 (Indonesia), which matches
        # this suite's standard test data. Left unautomated / not exposed here since our
        # scenarios don't need to change it - flag this if a future scenario does.

    def fill_profile(
        self,
        *,
        company_name: str,
        email: str,
        phone: str,
        industry_type: str,
        company_type: str,
        language: str,
        street_address: str,
    ) -> None:
        self.company_name_input.fill(company_name)
        self.email_input.fill(email)
        self.phone_input.fill(phone)
        self.open_combobox_option("Choose Industry Type", industry_type)
        self.open_combobox_option("Choose Company Type", company_type)
        self.open_combobox_option("Choose Language", language)
        self.street_address_input.fill(street_address)

    def fill_address_cascade(
        self,
        *,
        country: str,
        province: str,
        city: str,
        district: str,
        sub_district: str,
    ) -> str:
        """
        Fill Country -> Province -> City -> District -> Sub District in order (each field
        only becomes enabled once its predecessor is chosen - confirmed live). Postal Code
        is NOT filled here: it is a `role="combobox"` that auto-populates with a single
        matching option once Sub District is chosen (confirmed live: selecting SENAYAN
        auto-filled Postal Code with "12190" - no manual interaction needed/possible before
        that point, since it stays disabled until Sub District is set).

        Returns the auto-filled postal code text so callers can assert it directly instead
        of re-deriving it, per the Tier 1/Tier 2 assertion guidance (assert the real
        displayed value, don't assume it).
        """
        self.open_combobox_option("Choose Country", country)
        self.open_combobox_option("Choose Province", province)
        self.open_combobox_option("Choose City", city)
        self.open_combobox_option("Choose District", district)
        self.open_combobox_option("Choose Sub District", sub_district)

        postal_code_combobox = self.page.get_by_role("combobox", name="Choose Postal Code")
        # Once Sub District is chosen the accessible name changes from "Choose Postal Code"
        # to the auto-filled value itself (confirmed live: became "12190") - so we can't
        # look it up by its old name. Fall back to reading the last combobox in the form
        # region instead.
        postal_code_combobox = self.page.get_by_role("combobox").last
        expect(postal_code_combobox).not_to_have_text("Choose Postal Code")
        return postal_code_combobox.inner_text()

    def click_next(self) -> "RegisterLegalPage":
        expect(self.next_button).to_be_enabled()
        self.next_button.click()
        return RegisterLegalPage(self.page)


class RegisterLegalPage(BasePage):
    """Step 2/3 - "Register Legal": optional legal document upload."""

    def __init__(self, page: Page):
        super().__init__(page)
        self.add_document_button = page.get_by_role("button", name="+ Add Document")
        self.next_button = page.get_by_role("button", name="Next")
        self.back_button = page.get_by_role("button", name="Back")

        # NOTE: confirmed live that "Next" is enabled with ZERO documents attached - the
        # "(optional)" label on "Legal Document (optional)" is accurate, not just cosmetic.

    def open_add_document_modal(self) -> "AddLegalDocumentModal":
        self.add_document_button.click()
        modal = AddLegalDocumentModal(self.page)
        expect(modal.heading).to_be_visible()
        return modal

    def click_next(self) -> "CreateBranchPage":
        self.next_button.click()
        return CreateBranchPage(self.page)


class AddLegalDocumentModal(BasePage):
    """
    "Add Legal Document" modal opened from RegisterLegalPage.

    TODO: the full option list for the "Legal Document" type dropdown was not enumerated
    during inspection (only the modal's overall structure was confirmed) - fill this in
    when TC-WEB-007 is implemented and the exact document type used is decided.
    """

    def __init__(self, page: Page):
        super().__init__(page)
        self.heading = page.get_by_text("Add Legal Document", exact=True)
        self.upload_file_link = page.get_by_text("Upload File Document")
        self.add_more_button = page.get_by_role("button", name="+ Add More")
        self.submit_button = page.get_by_role("button", name="Submit Document")
        self.cancel_button = page.get_by_role("button", name="Cancel")

    def choose_document_type(self, document_type: str) -> None:
        self.open_combobox_option("Choose Legal Document", document_type)

    def cancel(self) -> None:
        self.cancel_button.click()


class CreateBranchPage(BasePage):
    """
    Step 3/3 - "Create Your Branch".

    CORRECTION to an earlier assumption (recorded in the Phase 1 design notes as "Step 3
    fields are EMPTY by default"): confirmed live on 2026-08-21 that this is only half
    true. Branch Name is PRE-FILLED with "Headquarter" (shown with an "HQ" badge) - it is
    Street Address and Country that are empty by default. Because Branch Name already has a
    non-empty value, the on-page note "* by filling in the branch name column, it is
    mandatory to fill in all forms provided" is already in effect: Register stays disabled
    (confirmed live, even with the Agree checkbox checked) until Street Address and Country
    are also filled - either manually or via "Fill in with the same data from the Company
    records" (which copies Step 1's address, per the earlier-confirmed TC-WEB-006/008
    behavior).
    """

    def __init__(self, page: Page):
        super().__init__(page)
        self.branch_name_input = page.get_by_placeholder("Input Branch Name")
        self.fill_same_data_button = page.get_by_role(
            "button", name="Fill in with the same data from the Company records"
        )
        self.street_address_input = page.get_by_placeholder("Input Address")
        self.agree_checkbox_name = "Agree to our Policy and Terms and Conditions"
        self.register_button = page.get_by_role("button", name="Register")
        self.back_button = page.get_by_role("button", name="Back")

    def fill_in_with_company_data(self) -> None:
        """Clicks "Fill in with the same data from the Company records" (button becomes
        "Reset" afterwards - confirmed in the second UI-walkthrough round, see design
        notes)."""
        self.fill_same_data_button.click()

    def agree_to_terms(self) -> None:
        self.check_checkbox(self.agree_checkbox_name)

    def click_register(self) -> None:
        expect(self.register_button).to_be_enabled()
        self.register_button.click()
