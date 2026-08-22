"""
TC-WEB-006 — Add User to Company.

Precondition: the company created by TC-WEB-004 (test_register_company.py) still exists.
Cross-file ordering is enforced in web/conftest.py's `pytest_collection_modifyitems` - this
must run after TC-WEB-004 (creates the company) and before TC-WEB-007 (deletes it).
"""
from __future__ import annotations

import time

import allure
import pytest
from playwright.sync_api import expect

from web.pages.company_list_page import CompanyListPage
from .test_register_company import COMPANY

# Username has a confirmed 16-char client-side `maxlength` - "andipratama" (11) leaves room
# for only a 5-digit suffix.
_SUFFIX = str(int(time.time()))[-5:]

USER = {
    "name": "Andi Pratama",
    "username": f"andipratama{_SUFFIX}",
    "employee_id": "EMP001234",
    "email": f"andipratama{_SUFFIX}@example.com",
    "phone": "81234567890",
    "password": "ValidPass123!",
    "branch": "Headquarter",
}


@pytest.mark.tier1
def test_tc_web_006_add_user_to_company(page, base_url):
    with allure.step("Precondition: open the Company User page of an existing company"):
        company_list = CompanyListPage(page)
        company_list.goto(base_url)
        detail = company_list.open_manage(COMPANY["company_name"])
        company_user = detail.open_company_user_tab()

    with allure.step("Step 1: Click + Add User"):
        modal = company_user.open_add_user_modal()
        expect(modal.heading).to_be_visible()

    with allure.step("Step 2: Enter a name"):
        modal.name_input.fill(USER["name"])
        expect(modal.name_input).to_have_value(USER["name"])

    with allure.step("Step 3: Enter a username"):
        modal.username_input.fill(USER["username"])
        expect(modal.username_input).to_have_value(USER["username"])

    with allure.step("Step 4: Enter an employee ID"):
        modal.employee_id_input.fill(USER["employee_id"])
        expect(modal.employee_id_input).to_have_value(USER["employee_id"])

    with allure.step("Step 5: Enter an email address"):
        modal.email_input.fill(USER["email"])
        expect(modal.email_input).to_have_value(USER["email"])

    with allure.step("Step 6: Enter a phone number"):
        modal.phone_input.fill(USER["phone"])
        expect(modal.phone_input).to_have_value(USER["phone"])

    with allure.step("Step 7: Enter a password"):
        modal.password_input.fill(USER["password"])
        expect(modal.password_input).to_have_value(USER["password"])
        assert modal.password_input.get_attribute("type") == "password", (
            "Password field is not masked"
        )

    with allure.step("Step 8: Check the user status"):
        # Status User defaults to Active - nothing to click.
        expect(modal.status_active_radio).to_have_attribute("aria-checked", "true")

    with allure.step("Step 9: Click Next"):
        branch_step = modal.click_next()
        expect(branch_step.add_branch_button).to_be_visible()

    with allure.step("Step 10-11: Add Branch and select Headquarter"):
        branch_step.add_branch(USER["branch"])
        expect(page.get_by_text(USER["branch"], exact=False)).to_be_visible()

    with allure.step("Step 12: Click Submit Data"):
        branch_step.submit()
        expect(page.get_by_text("success", exact=False)).to_be_visible(timeout=10_000)
        expect(modal.heading).not_to_be_visible()

    with allure.step("Step 13: Check the company user list"):
        expect(company_user.row_for_username(USER["username"])).to_be_visible()
