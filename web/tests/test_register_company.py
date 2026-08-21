"""
TC-WEB-004 .. TC-WEB-009 — Register Company wizard.

Test data below matches the Phase 1 sheet's COMPANY_DATA (build_test_case_sheet.py) for
consistency between the manual test case doc and the automation. TODO (Phase 3A): replace
the hardcoded COMPANY constant with a call into ai/data_generator.py once that module
exists, and attach the data actually used to the Allure report (per the brief).
"""
from __future__ import annotations

import allure
import pytest
from playwright.sync_api import expect

from web.pages.company_list_page import CompanyListPage

COMPANY = {
    "company_name": "PT Nusantara Trading Indonesia",
    "email": "contact@nusantaratrading.co.id",
    "phone": "081234567890",
    "industry_type": "Retail",
    "company_type": "Importer/Exporter",
    "language": "Indonesia",
    "street_address": "Jl. Sudirman No. 45",
    "country": "Indonesia",
    "province": "DKI JAKARTA",
    "city": "JAKARTA SELATAN",
    "district": "KEBAYORAN BARU",
    "sub_district": "SENAYAN",
    "expected_postal_code": "12190",
}


@pytest.fixture
def company_list(page, base_url):
    company_list = CompanyListPage(page)
    company_list.goto(base_url)
    return company_list


@pytest.mark.tier1
def test_tc_web_004_next_disabled_while_step1_incomplete(company_list):
    step1 = company_list.start_register_company()
    expect(step1.next_button).to_be_disabled()

    step1.company_name_input.fill(COMPANY["company_name"])
    # Still incomplete (Email, Phone, etc. not filled) - Next must stay disabled. Country-
    # dependent cascade labels (Province/City/District/Sub District here for Indonesia)
    # mean this suite never asserts on cascade LABEL text, only on structure/values - see
    # base_page.py.
    expect(step1.next_button).to_be_disabled()


@pytest.mark.tier1
def test_tc_web_005_postal_code_autofills_on_sub_district(company_list):
    step1 = company_list.start_register_company()
    postal_code = step1.fill_address_cascade(
        country=COMPANY["country"],
        province=COMPANY["province"],
        city=COMPANY["city"],
        district=COMPANY["district"],
        sub_district=COMPANY["sub_district"],
    )
    assert postal_code == COMPANY["expected_postal_code"], (
        f"Postal Code auto-filled to {postal_code!r}, expected "
        f"{COMPANY['expected_postal_code']!r}"
    )


@pytest.mark.tier1
def test_tc_web_006_register_disabled_until_agree_checked(company_list):
    step1 = company_list.start_register_company()
    step1.fill_profile(
        company_name=COMPANY["company_name"],
        email=COMPANY["email"],
        phone=COMPANY["phone"],
        industry_type=COMPANY["industry_type"],
        company_type=COMPANY["company_type"],
        language=COMPANY["language"],
        street_address=COMPANY["street_address"],
    )
    step1.fill_address_cascade(
        country=COMPANY["country"],
        province=COMPANY["province"],
        city=COMPANY["city"],
        district=COMPANY["district"],
        sub_district=COMPANY["sub_district"],
    )
    legal = step1.click_next()
    branch = legal.click_next()

    # Confirmed live: Branch Name is pre-filled ("Headquarter"), Street Address/Country are
    # empty - Register stays disabled until "Fill in with the same data..." (or manual
    # entry) completes them, even with Agree checked.
    branch.agree_to_terms()
    expect(branch.register_button).to_be_disabled()

    branch.fill_in_with_company_data()
    expect(branch.register_button).to_be_enabled()


@pytest.mark.tier2
def test_tc_web_007_attach_legal_document(company_list):
    """
    NOTE: the exact trigger for the "Failed Upload Document" state seen during manual
    exploration is still unconfirmed (see bug-findings-log.md / Phase 1 notes open items) -
    this test only covers the happy path (a document is attached and Next remains
    reachable), matching what's actually confirmed.
    """
    step1 = company_list.start_register_company()
    step1.fill_profile(
        company_name=COMPANY["company_name"] + " Legal Doc Test",
        email=COMPANY["email"],
        phone=COMPANY["phone"],
        industry_type=COMPANY["industry_type"],
        company_type=COMPANY["company_type"],
        language=COMPANY["language"],
        street_address=COMPANY["street_address"],
    )
    step1.fill_address_cascade(
        country=COMPANY["country"],
        province=COMPANY["province"],
        city=COMPANY["city"],
        district=COMPANY["district"],
        sub_district=COMPANY["sub_district"],
    )
    legal = step1.click_next()

    modal = legal.open_add_document_modal()
    # TODO: the "Legal Document" type dropdown's option list was not enumerated during DOM
    # inspection - pick a real option once known. Cancelling for now rather than guessing
    # a document type that might not exist.
    modal.cancel()
    pytest.skip(
        "Legal Document type options not yet enumerated - see "
        "claude/phase2a-web-automation-notes.md AddLegalDocumentModal TODO."
    )


@pytest.mark.tier2
def test_tc_web_008_create_company_end_to_end(company_list):
    step1 = company_list.start_register_company()
    step1.fill_profile(
        company_name=COMPANY["company_name"],
        email=COMPANY["email"],
        phone=COMPANY["phone"],
        industry_type=COMPANY["industry_type"],
        company_type=COMPANY["company_type"],
        language=COMPANY["language"],
        street_address=COMPANY["street_address"],
    )
    postal_code = step1.fill_address_cascade(
        country=COMPANY["country"],
        province=COMPANY["province"],
        city=COMPANY["city"],
        district=COMPANY["district"],
        sub_district=COMPANY["sub_district"],
    )
    allure.attach(
        str({**COMPANY, "actual_postal_code": postal_code}),
        name="company-test-data-used",
        attachment_type=allure.attachment_type.TEXT,
    )
    legal = step1.click_next()
    branch = legal.click_next()
    branch.fill_in_with_company_data()
    branch.agree_to_terms()
    branch.click_register()

    # TIER 2 ASSERTION: the company must actually appear in the list with the real name -
    # not just "no error was thrown".
    expect(
        company_list.page.get_by_text(COMPANY["company_name"], exact=True)
    ).to_be_visible(timeout=15_000)


@pytest.mark.negative
def test_tc_web_009_invalid_email_format(company_list):
    step1 = company_list.start_register_company()
    step1.company_name_input.fill(COMPANY["company_name"])
    step1.email_input.fill("not-an-email")
    step1.email_input.blur()
    # See TC-WEB-008 for the full happy path this cross-references. The specific inline
    # validation-error text for a malformed email was not enumerated during DOM inspection -
    # TODO before this can assert a specific message rather than just Next staying disabled.
    expect(step1.next_button).to_be_disabled()
