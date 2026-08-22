"""
Shared Pytest fixtures for the web (Playwright) suite.

Auth strategy (per the brief: "Log in once per session and share auth via storage_state -
do not log in inside every test"): a session-scoped fixture logs in ONCE, saves Playwright's
`storage_state` to `web/.auth/storage_state.json`, and every test's `page` fixture starts
from that saved state instead of logging in again.
"""
from __future__ import annotations

import os
from pathlib import Path

import allure
import pytest
from dotenv import load_dotenv
from playwright.sync_api import sync_playwright

load_dotenv()

AUTH_DIR = Path(__file__).parent / ".auth"
STORAGE_STATE_PATH = AUTH_DIR / "storage_state.json"


@pytest.fixture(scope="session")
def base_url() -> str:
    return os.environ.get("ESUITE_BASE_URL", "https://esuite.edot.id")


@pytest.fixture(scope="session")
def playwright_instance():
    with sync_playwright() as p:
        yield p


@pytest.fixture(scope="session")
def browser(playwright_instance, pytestconfig):
    # `--headed` is registered by the pytest-playwright plugin (in requirements.txt) - we
    # reuse its flag rather than redefining one, to avoid an argparse conflict.
    headed = pytestconfig.getoption("headed", default=False)
    browser = playwright_instance.chromium.launch(headless=not headed)
    yield browser
    browser.close()


@pytest.fixture(scope="session")
def authenticated_storage_state(playwright_instance, browser, base_url):
    """Logs in ONCE per test session and persists the resulting storage_state to disk, so
    every test's `page` fixture can start already authenticated."""
    email = os.environ.get("ESUITE_LOGIN_EMAIL")
    password = os.environ.get("ESUITE_LOGIN_PASSWORD")
    if not email or not password:
        pytest.skip(
            "ESUITE_LOGIN_EMAIL / ESUITE_LOGIN_PASSWORD not set in .env - "
            "skipping anything that requires an authenticated session."
        )

    AUTH_DIR.mkdir(exist_ok=True)

    from playwright.sync_api import expect

    from web.pages.login_page import DashboardPage, SignInMethodPage

    context = browser.new_context()
    page = context.new_page()
    login = SignInMethodPage(page).goto(base_url)
    login.submit_identifier(email)
    login.submit_password(password)

    # Confirm we actually reached the dashboard before saving storage_state - saving state
    # from a not-actually-logged-in page would silently break every test that depends on it.
    expect(DashboardPage(page).welcome_greeting).to_be_visible(timeout=15_000)

    context.storage_state(path=str(STORAGE_STATE_PATH))
    context.close()
    return str(STORAGE_STATE_PATH)


@pytest.fixture
def page(browser, authenticated_storage_state, base_url):
    context = browser.new_context(storage_state=authenticated_storage_state)
    page = context.new_page()
    yield page
    context.close()


# TC-WEB-006/007 depend on the company TC-WEB-004 creates (and verifies), but pytest's
# default alphabetical-by-file order runs test_add_company_user.py/test_company_delete.py
# BEFORE test_register_company.py - the opposite of what's needed. Force the real order.
_TEST_ORDER = [
    "test_tc_web_001",
    "test_tc_web_002",
    "test_tc_web_003",
    "test_tc_web_004",  # creates the company and verifies it
    "test_tc_web_005",
    "test_tc_web_006",  # adds a Company User to it
    "test_tc_web_007",  # deletes it - must run last
]


def pytest_collection_modifyitems(items):
    def sort_key(item):
        for position, name in enumerate(_TEST_ORDER):
            if name in item.nodeid:
                return position
        return len(_TEST_ORDER)

    items.sort(key=sort_key)


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()
    if report.when == "call" and report.failed:
        page = item.funcargs.get("page")
        if page is not None:
            try:
                screenshot = page.screenshot(full_page=True)
                allure.attach(
                    screenshot,
                    name="failure-screenshot",
                    attachment_type=allure.attachment_type.PNG,
                )
            except Exception:
                # Never let screenshot capture itself mask the real test failure.
                pass
