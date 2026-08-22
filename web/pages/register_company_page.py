"""Page Objects for the 3-step "Register Company" wizard (Companies -> "+ Add Company")."""
from __future__ import annotations

from playwright.sync_api import Locator, Page, expect

from .base_page import BasePage


class RegisterCompanyStep1Page(BasePage):
    """Step 1/3 - "Register Company": company profile + address."""

    def __init__(self, page: Page):
        super().__init__(page)
        self.company_name_input = page.get_by_placeholder("Input Company Name")
        self.email_input = page.get_by_placeholder("Input Email")
        # There is no on-blur/inline validation for email format - this only appears as a
        # SUBMIT-TIME check, after clicking Next while every other required field is filled
        # and Email is still malformed. It also doesn't clear itself once Email is
        # corrected - it stays until the next successful Next click.
        self.email_error_text = page.get_by_text(
            "Please provide a valid email address", exact=True
        )
        self.phone_input = page.get_by_placeholder("Input Phone")
        self.street_address_input = page.get_by_placeholder("Input Address")
        self.country_combobox = page.get_by_role("combobox").filter(
            has_text="Choose Country"
        )
        self.next_button = page.get_by_role("button", name="Next")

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
        # Waits out the async name-validation call that gates Next.
        self.page.wait_for_load_state("networkidle")
        self.email_input.fill(email)
        self.phone_input.fill(phone)
        self.open_combobox_option("Choose Industry Type", industry_type)
        self.open_combobox_option("Choose Company Type", company_type)
        self.open_combobox_option("Choose Language", language)
        self.street_address_input.fill(street_address)

    def postal_code_combobox(self) -> Locator:
        """The Postal Code field is itself a `role="combobox"` (read-only, auto-filled once
        Sub District is chosen) - it's the last combobox on the step, since it can't be
        found by placeholder text once populated (see `fill_address_cascade`)."""
        return self.page.get_by_role("combobox").last

    def open_country_dropdown(self) -> tuple[str, list[str]]:
        """Open Country without selecting yet. Returns (text shown before opening, visible
        option texts) - the trigger stops matching `role="combobox"` the instant it opens
        (the whole control swaps structure), so its "no country selected yet" state has to
        be read BEFORE the click, not asserted while the dropdown is open.

        Leaves the dropdown open - caller must press Escape to close it before calling
        `fill_address_cascade`, which opens it again fresh."""
        before_text = self.country_combobox.inner_text()
        self.country_combobox.click()
        options = self.page.locator('[role="option"], li')
        expect(options.first).to_be_visible()
        return before_text, options.all_inner_texts()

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
        only enables once its predecessor is chosen). Postal Code auto-populates once Sub
        District is chosen - not filled here, just read back so callers can assert the
        real displayed value.
        """
        self.open_combobox_option("Choose Country", country)
        self.open_combobox_option("Choose Province", province)
        self.open_combobox_option("Choose City", city)
        self.open_combobox_option("Choose District", district)
        self.open_combobox_option("Choose Sub District", sub_district)

        # Postal Code's displayed text changes once auto-filled, so it can't be found by
        # its "Choose Postal Code" placeholder text anymore - it's the last combobox.
        postal_code_combobox = self.postal_code_combobox()
        expect(postal_code_combobox).not_to_have_text("Choose Postal Code")
        return postal_code_combobox.inner_text()

    def click_next(self) -> "RegisterLegalPage":
        expect(self.next_button).to_be_enabled(timeout=5_000)
        self.next_button.click()
        legal = RegisterLegalPage(self.page)
        expect(legal.add_document_button).to_be_visible()
        return legal


class RegisterLegalPage(BasePage):
    """Step 2/3 - "Register Legal": optional legal document upload."""

    def __init__(self, page: Page):
        super().__init__(page)
        self.add_document_button = page.get_by_role("button", name="+ Add Document")
        self.next_button = page.get_by_role("button", name="Next")
        self.back_button = page.get_by_role("button", name="Back")

    def open_add_document_modal(self) -> "AddLegalDocumentModal":
        self.add_document_button.click()
        modal = AddLegalDocumentModal(self.page)
        expect(modal.heading).to_be_visible()
        return modal

    def click_next(self) -> "CreateBranchPage":
        self.next_button.click()
        branch = CreateBranchPage(self.page)
        expect(branch.branch_name_input).to_be_visible()
        return branch


class AddLegalDocumentModal(BasePage):
    """
    "Add Legal Document" modal opened from RegisterLegalPage. Document type options:
    "Identification Card" and "Business Document".

    `get_by_role(...)` finds nothing for any button/combobox inside this specific modal,
    even though the markup is identical to the rest of the app - CSS/text locators are used
    here instead as the working fallback.
    """

    def __init__(self, page: Page):
        super().__init__(page)
        self.heading = page.get_by_text("Add Legal Document", exact=True)
        self.document_type_combobox = page.locator('[role="combobox"]').filter(
            has_text="Choose Legal Document"
        )
        self.upload_file_link = page.get_by_text("Upload File Document")
        self.file_input = page.locator('input[type="file"]')
        self.add_more_button = page.locator('button:has-text("+ Add More")')
        self.submit_button = page.locator('button:has-text("Submit Document")')
        self.cancel_button = page.locator('button:has-text("Cancel")')

    def choose_document_type(self, document_type: str) -> None:
        self.document_type_combobox.click()
        self.page.get_by_text(document_type, exact=True).click()

    def upload_file(self, file_path: str) -> None:
        self.file_input.set_input_files(file_path)
        expect(self.page.get_by_text("Success", exact=False)).to_be_visible()

    def submit(self) -> "RegisterLegalPage":
        expect(self.submit_button).to_be_enabled()
        self.submit_button.click()
        return RegisterLegalPage(self.page)

    def cancel(self) -> None:
        self.cancel_button.click()


class CreateBranchPage(BasePage):
    """
    Step 3/3 - "Create Your Branch". Branch Name is sometimes pre-filled with "Headquarter"
    and sometimes arrives empty (an async default that doesn't always resolve before the
    field renders), so this suite doesn't assert a specific value here - see TC-WEB-006.
    """

    def __init__(self, page: Page):
        super().__init__(page)
        self.branch_name_input = page.get_by_placeholder("Input Branch Name")
        self.fill_same_data_button = page.get_by_role(
            "button", name="Fill in with the same data from the Company records"
        )
        self.street_address_input = page.get_by_placeholder("Input Address")
        # This checkbox's <label for="c1"> doesn't match its own id="select-all" - a broken
        # label association, so it has no accessible name. It's the only checkbox on this
        # step, so role alone is unambiguous.
        self.agree_checkbox = page.get_by_role("checkbox")
        self.register_button = page.get_by_role("button", name="Register")
        self.back_button = page.get_by_role("button", name="Back")

    def fill_in_with_company_data(self) -> None:
        """
        Clicks "Fill in with the same data from the Company records" if that button is
        rendered - it only appears when Branch Name pre-filled with "Headquarter" (see
        class docstring), which is when Street Address/Country also become required.
        """
        if self.fill_same_data_button.count() and self.fill_same_data_button.is_visible():
            self.fill_same_data_button.click()

    def agree_to_terms(self) -> None:
        self.check_checkbox_locator(self.agree_checkbox)

    def click_register(self) -> None:
        expect(self.register_button).to_be_enabled()
        self.register_button.click()
