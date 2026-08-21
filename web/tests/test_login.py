"""
TC-WEB-001, TC-WEB-002, TC-WEB-003 — login (valid, wrong password, unregistered email).

These tests intentionally do NOT use the shared `authenticated_storage_state`/`page`
fixtures from conftest.py (unlike every other test file) - login itself is what's under
test here, so each test needs a fresh, unauthenticated context.
"""
from __future__ import annotations

import os

import pytest
from playwright.sync_api import expect

from web.pages.login_page import SignInMethodPage


@pytest.fixture
def fresh_page(browser):
    context = browser.new_context()
    page = context.new_page()
    yield page
    context.close()


@pytest.mark.tier1
def test_tc_web_001_login_valid(fresh_page, base_url):
    email = os.environ.get("ESUITE_LOGIN_EMAIL")
    password = os.environ.get("ESUITE_LOGIN_PASSWORD")
    if not email or not password:
        pytest.skip("ESUITE_LOGIN_EMAIL / ESUITE_LOGIN_PASSWORD not set in .env")

    login = SignInMethodPage(fresh_page).goto(base_url)
    login.submit_identifier(email)
    # TODO: password step not yet confirmed against the real DOM - see
    # web/pages/login_page.py's module docstring. Once confirmed:
    #   login.submit_password(password)
    #   expect(fresh_page.get_by_role("link", name="Companies")).to_be_visible()
    pytest.skip(
        "Login password step is pending DOM confirmation (see "
        "claude/phase2a-web-automation-notes.md 'Remaining open item') - implemented up to "
        "the identifier step only."
    )


@pytest.mark.negative
def test_tc_web_002_login_wrong_password(fresh_page, base_url):
    email = os.environ.get("ESUITE_LOGIN_EMAIL")
    if not email:
        pytest.skip("ESUITE_LOGIN_EMAIL not set in .env")

    login = SignInMethodPage(fresh_page).goto(base_url)
    login.submit_identifier(email)
    # TODO: same gap as TC-WEB-001 - the password step itself isn't confirmed yet, so this
    # can't submit "WrongPass123" and assert the error until that's resolved.
    pytest.skip(
        "Login password step is pending DOM confirmation - see test_tc_web_001 and "
        "claude/phase2a-web-automation-notes.md."
    )


@pytest.mark.negative
def test_tc_web_003_login_unregistered_email(fresh_page, base_url):
    """
    Confirmed live (2026-08-21, not just via screenshot): submitting an email with no
    account shows a modal, NOT an inline error. Exact copy asserted below.
    """
    login = SignInMethodPage(fresh_page).goto(base_url)
    login.submit_identifier("qa.automation.unregistered.probe@example.com")

    modal = login.expect_email_not_registered_modal()
    expect(modal.body_text).to_be_visible()
    expect(modal.yes_register_button).to_be_visible()

    # Confirmed live: "Edit" returns to the identifier screen WITHOUT silently registering
    # anything.
    returned_login = modal.click_edit()
    expect(returned_login.username_input).to_be_visible()
