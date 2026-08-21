"""
Page Object for the "My Company" list (Companies nav item -> /companies).

Confirmed via live DOM inspection on 2026-08-21.
"""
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

    def start_register_company(self) -> RegisterCompanyStep1Page:
        self.add_company_button.click()
        step1 = RegisterCompanyStep1Page(self.page)
        expect(step1.company_name_input).to_be_visible()
        return step1

    def company_card(self, company_name: str):
        """
        Returns the card (a text-containing region, last resort - justified: company
        cards have no data-testid/id and the only way to disambiguate one card from
        another is by the company name text they contain) for a company by its exact
        displayed name, scoped to avoid matching the same name inside another company's
        "Contact Us"/expired banner text.
        """
        return self.page.locator("div").filter(
            has=self.page.get_by_text(company_name, exact=True)
        ).first

    def manage_button_for(self, company_name: str):
        return self.company_card(company_name).get_by_role("button", name="Manage")

    def open_manage(self, company_name: str) -> "CompanyDetailPage":
        from .company_detail_page import CompanyDetailPage  # avoid circular import

        self.manage_button_for(company_name).click()
        detail = CompanyDetailPage(self.page)
        expect(detail.company_name_input).to_be_visible()
        return detail
