"""
TC-WEB-001, TC-WEB-002, TC-WEB-003 — login (valid, wrong password, unregistered email).

These tests intentionally do NOT use the shared `authenticated_storage_state`/`page`
fixtures from conftest.py (unlike every other test file) - login itself is what's under
test here, so each test needs a fresh, unauthenticated context.
"""
from __future__ import annotations

import os

import allure
import pytest
from playwright.sync_api import expect

from web.pages.login_page import DashboardPage, SignInMethodPage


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

    with allure.step("Step 1-2: Open eSuite and click Use Email or Username"):
        login = SignInMethodPage(fresh_page).goto(base_url)

    with allure.step("Step 3: Enter a valid email and submit"):
        login.submit_identifier(email)
        expect(login.password_input).to_be_visible()

    with allure.step("Step 4: Enter a valid password and click Log In"):
        login.submit_password(password)

    with allure.step("Step 5: Check the dashboard"):
        dashboard = DashboardPage(fresh_page)
        expect(dashboard.welcome_greeting).to_be_visible()
        expect(dashboard.companies_nav_link).to_be_visible()


@pytest.mark.negative
def test_tc_web_002_login_wrong_password(fresh_page, base_url):
    email = os.environ.get("ESUITE_LOGIN_EMAIL")
    if not email:
        pytest.skip("ESUITE_LOGIN_EMAIL not set in .env")

    with allure.step("Step 1: Open eSuite and click Use Email or Username"):
        login = SignInMethodPage(fresh_page).goto(base_url)

    with allure.step("Step 2: Enter a valid email and submit"):
        login.submit_identifier(email)
        expect(login.password_input).to_be_visible()

    with allure.step("Step 3: Enter an incorrect password and click Log In"):
        login.submit_password("WrongPass123!")
        login.expect_incorrect_password_error()


@pytest.mark.negative
def test_tc_web_003_login_unregistered_email(fresh_page, base_url):
    with allure.step("Step 1: Open eSuite and click Use Email or Username"):
        login = SignInMethodPage(fresh_page).goto(base_url)

    with allure.step("Step 2: Enter an unregistered email and submit"):
        login.submit_identifier("qa.automation.unregistered.probe@example.com")
        modal = login.expect_email_not_registered_modal()
        expect(modal.body_text).to_be_visible()
        expect(modal.yes_register_button).to_be_visible()

    with allure.step("Step 3: Click Edit"):
        returned_login = modal.click_edit()
        expect(returned_login.username_input).to_be_visible()
