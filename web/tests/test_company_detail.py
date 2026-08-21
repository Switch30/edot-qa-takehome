"""
TC-WEB-010 — verify company detail field-by-field.

Precondition: the company created by TC-WEB-008 (test_register_company.py) still exists.
Playwright/pytest don't guarantee test file/function ORDER across files by default - run
this suite with `-p no:randomly` (or whatever ordering plugin is configured) if one is ever
added, or rely on pytest's default same-file top-to-bottom / alphabetical-file order, which
happens to put test_company_detail.py after test_register_company.py alphabetically. TODO:
make this an explicit dependency (e.g. a shared fixture that creates-if-missing) rather than
relying on file-name ordering, before this suite is considered final.
"""
from __future__ import annotations

from playwright.sync_api import expect

from web.pages.company_list_page import CompanyListPage
from .test_register_company import COMPANY


def test_tc_web_010_verify_company_detail_fields(page, base_url):
    company_list = CompanyListPage(page)
    company_list.goto(base_url)
    detail = company_list.open_manage(COMPANY["company_name"])

    # TIER 2 ASSERTION: assert the actual field VALUES, not just that the page loaded.
    expect(detail.company_name_input).to_have_value(COMPANY["company_name"])
    # Industry Type / Company Type / address fields render as this app's custom comboboxes
    # (see base_page.py) - their current value IS their accessible name/visible text.
    expect(page.get_by_role("combobox", name=COMPANY["industry_type"])).to_be_visible()
    expect(page.get_by_text(COMPANY["email"], exact=True)).to_be_visible()

    # CANDIDATE PRODUCT DEFECT (flagged, not silently skipped - see
    # claude/phase1-test-case-design-notes.md TC-WEB-010 and bug-findings-log.md): manual
    # exploration on 2026-08-21 found Postal Code showing empty/placeholder on this exact
    # screen instead of the value set at creation ("12190"). This assertion is left ENABLED
    # deliberately - if it fails, that is itself useful evidence for Phase 3B's failure
    # triage (a real product-bug candidate, not a locator/script defect), not something to
    # weaken or skip per the brief's guardrails ("AI must never weaken, skip or rewrite an
    # assertion... a failing test stays failing").
    postal_code_field = page.get_by_role("combobox").last
    expect(postal_code_field).to_have_text(COMPANY["expected_postal_code"])
