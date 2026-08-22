"""Page Object for the "My Company" list (Companies nav item -> /companies)."""
from __future__ import annotations

from playwright.sync_api import Page, expect

from .base_page import BasePage
from .register_company_page import RegisterCompanyStep1Page


class CompanyListPage(BasePage):
    def __init__(self, page: Page):
        super().__init__(page)
        self.add_company_button = page.get_by_role("button", name="+ Add Company")

    def goto(self, base_url: str) -> None:
        self.page.goto(f"{base_url}/companies")
        self.page.wait_for_load_state("networkidle")

    def start_register_company(self) -> RegisterCompanyStep1Page:
        self.add_company_button.click()
        step1 = RegisterCompanyStep1Page(self.page)
        expect(step1.company_name_input).to_be_visible()
        # Waits out Step 1's own async setup calls before any field interaction.
        self.page.wait_for_load_state("networkidle")
        return step1

    def company_card(self, company_name: str):
        """
        The card (last-resort text locator - no data-testid/id on cards) for a company by
        its exact displayed name. With ~500 companies on this account, `.first` on a naive
        `locator("div").filter(has=name)` matches the outermost/broadest div, not the
        specific card - filtering on both the name AND a "Manage" button, then taking
        `.last`, converges on the innermost matching div instead.
        """
        return self.page.locator("div").filter(
            has=self.page.get_by_text(company_name, exact=True)
        ).filter(
            has=self.page.get_by_role("button", name="Manage")
        ).last

    def manage_button_for(self, company_name: str):
        return self.company_card(company_name).get_by_role("button", name="Manage")

    def open_manage(self, company_name: str) -> "CompanyDetailPage":
        from .company_detail_page import CompanyDetailPage  # avoid circular import

        self.manage_button_for(company_name).click()
        detail = CompanyDetailPage(self.page)
        expect(detail.company_name_input).to_be_visible()

        # The in-app SPA navigation to Manage never populates the form on its own - a
        # reload does, but only once the backend has propagated the data. Bounded
        # reload-poll, not a blind retry: each iteration is cheap and stops the instant
        # data shows up.
        for _ in range(20):
            if detail.company_name_input.input_value():
                return detail
            self.page.reload()
            expect(detail.company_name_input).to_be_visible()
            self.page.wait_for_timeout(1_000)

        expect(detail.company_name_input).not_to_have_value("", timeout=1_000)
        return detail
