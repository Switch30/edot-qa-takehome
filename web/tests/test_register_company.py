"""
TC-WEB-004 — Create a company with valid data (register wizard end-to-end, then verify the
created record). TC-WEB-005 — validate company email format.

Test data (Phase 3A): `ai.data_generator.generate_company_data()` produces the free-text
fields (name/email/phone/address) via AI, validated against `ai/schemas.py`'s constraints
and falling back to Faker if no AI_API_KEY is configured or the AI output doesn't validate
after a retry (see AI_USAGE.md). Dropdown-constrained fields (industry, location cascade,
etc.) come from a curated, confirmed-live context pool, never from the AI - see
`ai/schemas.py`'s module docstring for why. A run-unique suffix is appended to Company
Name/Email here regardless of data source (see README "Known issues" - a fixed value reused
across repeated runs against this shared account eventually leaves Next stuck disabled, and
this app rejects a repeat Company Name); the generator already caps the base name at 18
chars so the suffix still fits under the app's hard 30-char limit, which CLEARS the field
instead of truncating it when exceeded.
"""
from __future__ import annotations

import time
from pathlib import Path

import allure
import pytest
from playwright.sync_api import expect

from ai.data_generator import generate_company_data
from web.pages.company_list_page import CompanyListPage

_RUN_SUFFIX = str(int(time.time()))[-6:]
_GENERATED, DATA_SOURCE = generate_company_data()

COMPANY = {
    **_GENERATED,
    "company_name": f"{_GENERATED['company_name']} {_RUN_SUFFIX}",
    # No "+" here - the app's own submit-time validation rejects it (see README
    # "Known issues"), even though it's a valid RFC 5321 address.
    "email": _GENERATED["email"].replace("@", f".{_RUN_SUFFIX}@"),
}

LEGAL_DOCUMENT_TYPE = "Business Document"
LEGAL_DOCUMENT_FIXTURE = Path(__file__).parent / "fixtures" / "dummy_legal_doc.png"


@pytest.fixture
def company_list(page, base_url):
    company_list = CompanyListPage(page)
    company_list.goto(base_url)
    return company_list


@pytest.mark.tier1
def test_tc_web_004_create_company_with_valid_data(company_list, base_url):
    with allure.step("Step 1: Click + Add Company"):
        step1 = company_list.start_register_company()
        expect(step1.company_name_input).to_be_visible()

    with allure.step("Step 2: Enter Company Name"):
        step1.company_name_input.fill(COMPANY["company_name"])
        step1.page.wait_for_load_state("networkidle")
        expect(step1.company_name_input).to_have_value(COMPANY["company_name"])

    with allure.step("Step 3: Enter Email"):
        step1.email_input.fill(COMPANY["email"])
        expect(step1.email_input).to_have_value(COMPANY["email"])

    with allure.step("Step 4: Enter Phone"):
        step1.phone_input.fill(COMPANY["phone"])
        expect(step1.phone_input).to_have_value(COMPANY["phone"])

    with allure.step("Step 5: Select Industry Type"):
        step1.open_combobox_option("Choose Industry Type", COMPANY["industry_type"])
        expect(step1.combobox_showing(COMPANY["industry_type"])).to_be_visible()

    with allure.step("Step 6: Select Company Type"):
        step1.open_combobox_option("Choose Company Type", COMPANY["company_type"])
        expect(step1.combobox_showing(COMPANY["company_type"])).to_be_visible()

    with allure.step("Step 7: Select Language"):
        step1.open_combobox_option("Choose Language", COMPANY["language"])
        # Language and Country can both show "Indonesia" - disambiguate by label, not just
        # value (see base_page.py's `combobox_after_label`).
        expect(step1.combobox_after_label("Language")).to_have_text(COMPANY["language"])

    with allure.step("Step 8: Enter Street Address"):
        step1.street_address_input.fill(COMPANY["street_address"])
        expect(step1.street_address_input).to_have_value(COMPANY["street_address"])

    with allure.step("Step 9: Open the Country dropdown"):
        before_text, options = step1.open_country_dropdown()
        assert before_text == "Choose Country", f"country already showed {before_text!r}"
        assert COMPANY["country"] in options, f"{COMPANY['country']!r} not in {options!r}"
        step1.page.keyboard.press("Escape")

    with allure.step("Step 10: Select Country"):
        step1.open_combobox_option("Choose Country", COMPANY["country"])
        # Same "Indonesia"-collides-with-Language reason as Step 7 above.
        expect(step1.combobox_after_label("Country")).to_have_text(COMPANY["country"])

    with allure.step("Step 11: Select Province"):
        step1.open_combobox_option("Choose Province", COMPANY["province"])
        expect(step1.combobox_showing(COMPANY["province"])).to_be_visible()

    with allure.step("Step 12: Select City"):
        step1.open_combobox_option("Choose City", COMPANY["city"])
        expect(step1.combobox_showing(COMPANY["city"])).to_be_visible()

    with allure.step("Step 13: Select District"):
        step1.open_combobox_option("Choose District", COMPANY["district"])
        expect(step1.combobox_showing(COMPANY["district"])).to_be_visible()

    with allure.step("Step 14: Select Sub District"):
        step1.open_combobox_option("Choose Sub District", COMPANY["sub_district"])
        postal_code_combobox = step1.page.get_by_role("combobox").last
        expect(postal_code_combobox).to_have_text(COMPANY["expected_postal_code"])

    with allure.step("Step 15: Next stays disabled while a required field is cleared"):
        step1.company_name_input.fill("")
        expect(step1.next_button).to_be_disabled()

    with allure.step("Step 16: Complete all required fields"):
        step1.company_name_input.fill(COMPANY["company_name"])
        step1.page.wait_for_load_state("networkidle")
        expect(step1.next_button).to_be_enabled(timeout=5_000)

    with allure.step("Step 17: Click Next"):
        legal = step1.click_next()

    with allure.step("Step 18: Click + Add Document"):
        modal = legal.open_add_document_modal()

    with allure.step("Step 19: Select a document type"):
        modal.choose_document_type(LEGAL_DOCUMENT_TYPE)
        # `document_type_combobox` is filtered on its pre-selection placeholder text, so
        # re-locate by the new displayed text instead (`get_by_role` finds nothing in this
        # modal - see AddLegalDocumentModal's docstring).
        expect(
            modal.page.locator('[role="combobox"]').filter(has_text=LEGAL_DOCUMENT_TYPE)
        ).to_be_visible()

    with allure.step("Step 20: Upload a valid document"):
        modal.upload_file(str(LEGAL_DOCUMENT_FIXTURE))
        expect(modal.submit_button).to_be_enabled()

    with allure.step("Step 21: Click Submit Document"):
        legal = modal.submit()
        expect(legal.page.get_by_text(LEGAL_DOCUMENT_TYPE, exact=True)).to_be_visible()
        expect(legal.page.get_by_text(LEGAL_DOCUMENT_FIXTURE.name, exact=True)).to_be_visible()

    with allure.step("Step 22: Click Next"):
        branch = legal.click_next()

    with allure.step("Step 23: Fill in with the same data from the Company records"):
        branch.fill_in_with_company_data()
        expect(branch.street_address_input).to_have_value(COMPANY["street_address"])

    with allure.step("Step 24: Check Agree to Policy and Terms and Conditions"):
        branch.agree_to_terms()
        expect(branch.register_button).to_be_enabled()

    allure.attach(
        f"source: {DATA_SOURCE}\n\n{COMPANY}",
        name="company-test-data-used",
        attachment_type=allure.attachment_type.TEXT,
    )

    with allure.step("Step 25: Click Register"):
        branch.click_register()
        expect(
            company_list.page.get_by_text(COMPANY["company_name"], exact=True)
        ).to_be_visible(timeout=15_000)

    with allure.step("Step 26-28: Open Companies, locate, and open the created company"):
        company_list.goto(base_url)
        detail = company_list.open_manage(COMPANY["company_name"])

    with allure.step("Step 29: All company data matches the submitted data"):
        # TIER 2 ASSERTIONS: assert the actual field VALUES, not just that the page loaded.
        expect(detail.company_name_input).to_have_value(COMPANY["company_name"])
        expect(detail.field_combobox(COMPANY["industry_type"])).to_be_visible()
        expect(detail.field_combobox(COMPANY["company_type"])).to_be_visible()
        expect(detail.email_input).to_have_value(COMPANY["email"])
        expect(detail.mobile_number_input).to_have_value(COMPANY["phone"])
        expect(detail.company_address_textarea).to_have_text(COMPANY["street_address"])
        expect(detail.postal_code_input).to_have_value(COMPANY["expected_postal_code"])
        expect(detail.field_combobox(COMPANY["country"])).to_be_visible()
        expect(detail.field_combobox(COMPANY["province"])).to_be_visible()
        expect(detail.field_combobox(COMPANY["city"])).to_be_visible()
        expect(detail.field_combobox(COMPANY["district"])).to_be_visible()
        expect(detail.sub_district_combobox(COMPANY["sub_district"])).to_be_visible()

    with allure.step("Step 30: The uploaded document is listed in the Legal section"):
        detail.open_legal_tab()
        expect(detail.page.get_by_text(LEGAL_DOCUMENT_TYPE, exact=True)).to_be_visible()
        expect(detail.page.get_by_text(LEGAL_DOCUMENT_FIXTURE.name, exact=True)).to_be_visible()


@pytest.mark.negative
def test_tc_web_005_validate_company_email_format(company_list):
    with allure.step("Step 1: Enter a valid Company Name"):
        step1 = company_list.start_register_company()
        step1.company_name_input.fill(f"{COMPANY['company_name']} T005")
        step1.page.wait_for_load_state("networkidle")

    with allure.step("Step 2: Enter an invalid email format"):
        step1.email_input.fill("qa.nusantara")
        # Email format is checked at SUBMIT time, not on blur - the rest of the required
        # fields have to be filled and Next clicked once before the error actually surfaces.
        # Filled here, out of the test case's step order, so that click is meaningful.
        step1.phone_input.fill(COMPANY["phone"][:-3] + "005")
        step1.open_combobox_option("Choose Industry Type", COMPANY["industry_type"])
        step1.open_combobox_option("Choose Company Type", COMPANY["company_type"])
        step1.open_combobox_option("Choose Language", COMPANY["language"])
        step1.street_address_input.fill(COMPANY["street_address"])
        step1.open_combobox_option("Choose Country", COMPANY["country"])
        step1.open_combobox_option("Choose Province", COMPANY["province"])
        step1.open_combobox_option("Choose City", COMPANY["city"])
        step1.open_combobox_option("Choose District", COMPANY["district"])
        step1.open_combobox_option("Choose Sub District", COMPANY["sub_district"])
        expect(step1.next_button).to_be_enabled(timeout=5_000)
        step1.next_button.click()
        expect(step1.email_error_text).to_be_visible()
        # Still on Step 1 - the click was rejected, not a silent no-op.
        expect(step1.email_input).to_be_visible()

    with allure.step("Step 3: Enter a valid email format"):
        step1.email_input.fill(COMPANY["email"].replace("@", ".t005@"))

    with allure.step("Step 4: Remaining required fields were already completed in Step 2"):
        expect(step1.next_button).to_be_enabled()

    with allure.step("Step 5: Click Next"):
        legal = step1.click_next()
        expect(legal.add_document_button).to_be_visible()
