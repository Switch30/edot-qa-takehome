"""
Page Objects for a company's "Manage" screen: Profile Account (+ Delete), and Company User
(+ Add Company User modal).

Confirmed via live DOM inspection on 2026-08-21 against the real "QA Production" company
(Company ID 5049209 - the brief's fallback company). Sidebar has many more tabs (User
Group, Role & Permission, Legal, Currency, Exchange Rate, Sequence Number, Channel
Configuration, Approval Configuration, Approval Configuration V2, Language, Accounting,
Procurement, Synchronization) - out of scope for this suite (see
claude/bug-findings-log.md finding #2: some of these tabs have a known, out-of-scope,
intermittent self-closing bug) and not modeled here.
"""
from __future__ import annotations

from playwright.sync_api import Page, expect

from .base_page import BasePage


class CompanyDetailPage(BasePage):
    """Profile Account tab (the default tab landed on after clicking "Manage")."""

    def __init__(self, page: Page):
        super().__init__(page)
        self.company_name_input = page.get_by_placeholder("Input Company Name")
        # Company ID is shown read-only next to Company Name - no placeholder (it's
        # pre-filled), so we locate it via its preceding label text (last resort,
        # justified: no data-testid/id/name/aria-* on this field either).
        self.company_id_value = page.locator("label:has-text('Company ID') + input, "
                                              "label:has-text('Company ID') ~ input").first
        self.delete_button = page.get_by_role("button", name="Delete")
        self.save_changes_button = page.get_by_role("button", name="Save Changes")

        self.company_user_tab = page.get_by_text("Company User", exact=True)

        # CORRECTION vs. the registration wizard: this detail page confirmed live to use
        # the label "Zone" where the registration wizard uses "Sub District" for the same
        # concept - a real, confirmed UI-copy inconsistency between the two screens (not
        # yet added as a formal bug-log finding as of 2026-08-21 - flag for the user).
        # Also confirmed live: a "Number of Employee" dropdown exists on THIS screen only
        # (was not present anywhere in the registration wizard) - resolves the earlier
        # open item in the Phase 1 design notes about that field's origin.
        self.number_of_employee_combobox = page.get_by_role(
            "combobox", name="5 - 20 Employees"
        )  # NOTE: name will differ per company - re-locate by current text if reusing.

    def open_company_user_tab(self) -> "CompanyUserPage":
        self.company_user_tab.click()
        tab = CompanyUserPage(self.page)
        expect(tab.add_user_button).to_be_visible()
        return tab

    def open_delete_confirmation(self) -> "DeleteCompanyModal":
        self.delete_button.click()
        modal = DeleteCompanyModal(self.page)
        expect(modal.heading).to_be_visible()
        return modal


class DeleteCompanyModal(BasePage):
    """
    "Confirmation Delete" modal, opened from CompanyDetailPage.

    Exact copy confirmed live on 2026-08-21 (do not paraphrase this in tests - assert the
    real string):
      Heading: "Confirmation Delete"
      Body: "Are you agree to delete the company?\\nDeleting the company data will affect
             other related data. You will lose all data that connected to this company in
             this platform and your company platform. Please consider this notice before
             you agree to delete."
      Checkbox: "I understand & agree to delete"
      Buttons: "Cancel", "Confirm" (Confirm stays disabled until the checkbox is checked -
               confirmed live, matching the same disabled-until-valid pattern used
               throughout this app).
    """

    def __init__(self, page: Page):
        super().__init__(page)
        self.heading = page.get_by_text("Confirmation Delete", exact=True)
        self.agree_checkbox_name = "I understand & agree to delete"
        self.confirm_button = page.get_by_role("button", name="Confirm")
        self.cancel_button = page.get_by_role("button", name="Cancel")

    def confirm_delete(self) -> None:
        self.check_checkbox(self.agree_checkbox_name)
        expect(self.confirm_button).to_be_enabled()
        self.confirm_button.click()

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
    """
    "Add Company User" modal - General Info tab, then Branch tab.

    Confirmed live on 2026-08-21, matching claude/bug-findings-log.md finding #3 exactly:
    General Info (Name*, Status User Active/Inactive radio - defaults to Active, Username*,
    Employee ID, Email*, Phone*, Password*) -> "Next" -> Branch (Add Branch -> pick
    "Headquarter MCS" -> Add) -> Submit Data.

    KNOWN ISSUE this Page Object exists partly to DOCUMENT, not just automate: submitting
    this form for a newly-created company is confirmed to fail with HTTP 500
    (`{"status":500,"message":"error in account center","data":null}` - see
    bug-findings-log.md finding #3). The web suite still attempts this flow for real (per
    the brief: show the attempt is genuine, not skipped) and asserts on that specific
    failure when run against a fresh company, then the mobile suite falls back to the
    brief's fallback credentials. This was NOT re-tested against QA Production (an
    established company, not a fresh one) during DOM inspection, to avoid creating a stray
    user record in the shared environment without the user's go-ahead - see if she wants
    that tried deliberately to help isolate whether the bug is fresh-company-specific.
    """

    def __init__(self, page: Page):
        super().__init__(page)
        self.heading = page.get_by_text("Add Company User", exact=True)
        self.name_input = page.get_by_placeholder("Input Name")
        self.username_input = page.get_by_placeholder("Input Username")
        self.employee_id_input = page.get_by_placeholder("Input Employee ID")
        self.email_input = page.get_by_placeholder("Input Email")
        self.phone_input = page.get_by_placeholder("Input Phone")
        self.password_input = page.get_by_placeholder("Input Password")
        self.next_button = page.get_by_role("button", name="Next")
        # TODO: the modal's "X" close icon was seen but its accessible name was not
        # verified during DOM inspection - locate it via a screenshot-driven selector
        # before relying on it (e.g. page.get_by_role("button").filter(...) near the
        # heading), rather than guessing one here.

    def fill_general_info(
        self, *, name: str, username: str, email: str, phone: str, password: str
    ) -> None:
        self.name_input.fill(name)
        self.username_input.fill(username)
        self.email_input.fill(email)
        self.phone_input.fill(phone)
        self.password_input.fill(password)
        # Status User defaults to "Active" (confirmed live) - left as-is for our scenarios.

    def click_next(self) -> None:
        self.next_button.click()
