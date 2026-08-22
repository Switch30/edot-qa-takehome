"""
Page Objects for a company's "Manage" screen: Profile Account (+ Delete), Legal (document
list), and Company User (+ Add Company User modal, General Info -> Branch). The sidebar has
several more tabs, out of scope for this suite and not modeled here.
"""
from __future__ import annotations

from playwright.sync_api import Locator, Page, expect

from .base_page import BasePage


class CompanyDetailPage(BasePage):
    """Profile Account tab (the default tab landed on after clicking "Manage")."""

    def __init__(self, page: Page):
        super().__init__(page)
        self.company_name_input = page.get_by_placeholder("Input Company Name")
        self.company_id_value = page.get_by_placeholder("Input Company ID")
        self.email_input = page.get_by_placeholder("Input Email")
        self.mobile_number_input = page.get_by_placeholder("Input Mobile Number")
        self.company_address_textarea = page.get_by_placeholder("Input Company Address")
        # `placeholder` stays "Choose Postal Code" as a DOM attribute even once a real
        # value is set, so this locator remains valid after autofill.
        self.postal_code_input = page.get_by_placeholder("Choose Postal Code")
        self.delete_button = page.get_by_role("button", name="Delete")
        self.save_changes_button = page.get_by_role("button", name="Save Changes")
        self.company_user_tab = page.get_by_text("Company User", exact=True)
        self.legal_tab = page.get_by_text("Legal", exact=True)

    def field_combobox(self, current_value: str) -> Locator:
        """Industry Type, Company Type, Country, Province, City, District and Sub
        District/Zone (see below) all share the wizard's broken-accessible-name comboboxes
        (see base_page.py) - match on current displayed text via `combobox_showing`."""
        return self.combobox_showing(current_value)

    def sub_district_combobox(self, current_value: str) -> Locator:
        """This screen labels the same field "Zone" where the registration wizard calls it
        "Sub District". Alias for `field_combobox` so call sites can say what they mean."""
        return self.field_combobox(current_value)

    def open_company_user_tab(self) -> "CompanyUserPage":
        self.company_user_tab.click()
        tab = CompanyUserPage(self.page)
        expect(tab.add_user_button).to_be_visible()
        return tab

    def open_legal_tab(self) -> None:
        """TC-WEB-004 step 30 - the uploaded document is listed under Document List here."""
        self.legal_tab.click()
        expect(self.page.get_by_text("Legal Document", exact=True)).to_be_visible()

    def open_delete_confirmation(self) -> "DeleteCompanyModal":
        self.delete_button.click()
        modal = DeleteCompanyModal(self.page)
        expect(modal.heading).to_be_visible()
        return modal


class DeleteCompanyModal(BasePage):
    """"Confirmation Delete" modal, opened from CompanyDetailPage. Confirm stays disabled
    until the agree checkbox is checked."""

    def __init__(self, page: Page):
        super().__init__(page)
        self.heading = page.get_by_text("Confirmation Delete", exact=True)
        # Same broken label association as the Register-Company Agree checkbox (see
        # CreateBranchPage.agree_checkbox) - the only checkbox in this modal, so role
        # alone is unambiguous.
        self.agree_checkbox = page.get_by_role("checkbox")
        self.confirm_button = page.get_by_role("button", name="Confirm")
        self.cancel_button = page.get_by_role("button", name="Cancel")

    def confirm_delete(self) -> None:
        self.check_checkbox_locator(self.agree_checkbox)
        expect(self.confirm_button).to_be_enabled()
        self.confirm_button.click()
        # The delete call is async - wait it out so a caller that immediately re-navigates
        # to the list doesn't race the backend and still see the "deleted" record.
        self.page.wait_for_load_state("networkidle")

    def cancel(self) -> None:
        self.cancel_button.click()


class CompanyUserPage(BasePage):
    """"Company User" tab: user list + "+ Add User"."""

    def __init__(self, page: Page):
        super().__init__(page)
        self.add_user_button = page.get_by_role("button", name="+ Add User")
        self.search_input = page.get_by_placeholder("Search")

    def row_for_username(self, username: str):
        return self.page.locator("tr").filter(has_text=username).first

    def open_add_user_modal(self) -> "AddCompanyUserModal":
        self.add_user_button.click()
        modal = AddCompanyUserModal(self.page)
        expect(modal.heading).to_be_visible()
        return modal


class AddCompanyUserModal(BasePage):
    """"Add Company User" modal - General Info tab, then Branch tab."""

    def __init__(self, page: Page):
        super().__init__(page)
        self.heading = page.get_by_text("Add Company User", exact=True)
        self.name_input = page.get_by_placeholder("Input Name")
        # Status User is a custom radio pair (Active/Inactive, no accessible name on either
        # button - same broken-label pattern as base_page.py's checkboxes) that defaults to
        # Active; DOM order is Active then Inactive.
        self.status_active_radio = page.get_by_role("radio").first
        self.username_input = page.get_by_placeholder("Input Username")
        self.employee_id_input = page.get_by_placeholder("Input Employee ID")
        self.email_input = page.get_by_placeholder("Input Email")
        self.phone_input = page.get_by_placeholder("Input Phone")
        self.password_input = page.get_by_placeholder("Input Password")
        self.next_button = page.get_by_role("button", name="Next")

    def fill_general_info(
        self, *, name: str, username: str, email: str, phone: str, password: str
    ) -> None:
        self.name_input.fill(name)
        self.username_input.fill(username)
        self.email_input.fill(email)
        self.phone_input.fill(phone)
        self.password_input.fill(password)

    def click_next(self) -> "AddCompanyUserBranchStep":
        self.next_button.click()
        branch = AddCompanyUserBranchStep(self.page)
        expect(branch.add_branch_button).to_be_visible()
        return branch


class AddCompanyUserBranchStep(BasePage):
    """Branch tab of the Add Company User modal (reached via `AddCompanyUserModal
    .click_next`)."""

    def __init__(self, page: Page):
        super().__init__(page)
        self.add_branch_button = page.get_by_role("button", name="Add Branch", exact=True)
        self.submit_button = page.get_by_role("button", name="Submit Data")
        self.back_button = page.get_by_role("button", name="Back")
        self.submit_error_text = page.get_by_text("error in account center", exact=False)

    def add_branch(self, branch_name: str) -> None:
        self.add_branch_button.click()
        modal = AddBranchModal(self.page)
        expect(modal.heading).to_be_visible()
        modal.select_branch(branch_name)
        modal.add_button.click()
        expect(modal.heading).not_to_be_visible()

    def submit(self) -> None:
        expect(self.submit_button).to_be_enabled()
        self.submit_button.click()


class AddBranchModal(BasePage):
    """"Add Branch" modal opened from the Add Company User Branch tab."""

    def __init__(self, page: Page):
        super().__init__(page)
        # The "Add Branch" BUTTON that opens this modal stays in the DOM while it's open, so
        # a plain text locator for the heading is a strict-mode violation. This dialog's
        # content pane carries `data-testid="content"` (present only while mounted), which
        # disambiguates AND gives a clean open/closed signal.
        self.heading = page.get_by_test_id("content").get_by_text("Add Branch", exact=True)
        self.search_input = page.get_by_placeholder("Search")
        self.add_button = page.get_by_role("button", name="Add", exact=True)
        self.cancel_button = page.get_by_role("button", name="Cancel")

    def select_branch(self, branch_name: str) -> None:
        row = self.page.locator("div, li").filter(
            has=self.page.get_by_text(branch_name, exact=False)
        ).last
        row.get_by_role("checkbox").click()
