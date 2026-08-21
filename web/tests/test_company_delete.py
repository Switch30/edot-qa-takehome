"""
TC-WEB-011 — delete/cleanup. Must run LAST relative to TC-WEB-008/010 (see the ordering
caveat in test_company_detail.py) - this is what keeps the shared environment clean, per
the brief ("This is a shared environment; leftover data counts against you.").
"""
from __future__ import annotations

from playwright.sync_api import expect

from web.pages.company_list_page import CompanyListPage
from .test_register_company import COMPANY


def test_tc_web_011_delete_company_cleanup(page, base_url):
    company_list = CompanyListPage(page)
    company_list.goto(base_url)
    detail = company_list.open_manage(COMPANY["company_name"])

    modal = detail.open_delete_confirmation()
    # Confirmed live: exact copy, and Confirm stays disabled until the checkbox is checked.
    expect(modal.confirm_button).to_be_disabled()
    modal.confirm_delete()

    # TIER 2 ASSERTION: the record must actually be GONE, not just that a success toast
    # appeared.
    company_list.goto(base_url)
    expect(page.get_by_text(COMPANY["company_name"], exact=True)).not_to_be_visible()
