"""
TC-WEB-007 — Delete the created company. Must run LAST relative to TC-WEB-004/006 - order is
enforced in web/conftest.py's `pytest_collection_modifyitems`.
"""
from __future__ import annotations

import allure
from playwright.sync_api import expect

from web.pages.company_list_page import CompanyListPage
from .test_register_company import COMPANY


def test_tc_web_007_delete_company(page, base_url):
    with allure.step("Step 1: Open Companies -> Manage"):
        company_list = CompanyListPage(page)
        company_list.goto(base_url)

    with allure.step("Step 2: Locate the created company"):
        expect(page.get_by_text(COMPANY["company_name"], exact=True)).to_be_visible()

    with allure.step("Step 3: Select the created company and click Delete"):
        detail = company_list.open_manage(COMPANY["company_name"])
        modal = detail.open_delete_confirmation()

    with allure.step("Step 4: Check I understand & agree to delete"):
        expect(modal.confirm_button).to_be_disabled()
        modal.check_checkbox_locator(modal.agree_checkbox)
        expect(modal.confirm_button).to_be_enabled()

    with allure.step("Step 5: Click Confirm"):
        modal.confirm_button.click()
        modal.page.wait_for_load_state("networkidle")

    with allure.step("Step 6: Search for the deleted company"):
        company_list.goto(base_url)
        expect(page.get_by_text(COMPANY["company_name"], exact=True)).not_to_be_visible()
