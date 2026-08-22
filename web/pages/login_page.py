"""
Page Objects for the eSuite login flow.

Login is not a form on esuite.edot.id itself - an unauthenticated visit redirects (OIDC) to
a separate app, cronus.edot.id ("eDOT Account Center"), which (unlike eSuite - see
base_page.py) does use real `name` attributes on its form fields.

Flow: (1) "Sign In" screen -> "Use Email or Username" button. (2) "Login With Email or
Username" screen, `input[name="username"]`. (3) An unregistered email shows the "Email Not
Registered" modal (TC-WEB-003). A registered identifier instead reveals a password field
in place on the same screen. (4) A wrong password redirects back to the identifier screen
with an "Incorrect password" error banner. (5) A correct password lands on the dashboard
("Welcome Back," + "Companies" nav link).
"""
from __future__ import annotations

from playwright.sync_api import Page, expect

from .base_page import BasePage


class SignInMethodPage(BasePage):
    """The first cronus.edot.id screen reached from an unauthenticated esuite.edot.id."""

    def __init__(self, page: Page):
        super().__init__(page)
        self.use_email_or_username_button = page.get_by_role(
            "button", name="Use Email or Username"
        )
        self.create_account_link = page.get_by_role("button", name="Create Account")

    def goto(self, esuite_base_url: str) -> "LoginPage":
        self.page.goto(esuite_base_url)
        expect(self.use_email_or_username_button).to_be_visible()
        self.use_email_or_username_button.click()
        login = LoginPage(self.page)
        expect(login.username_input).to_be_visible()
        return login


class LoginPage(BasePage):
    """"Login With Email or Username" screen (cronus.edot.id)."""

    def __init__(self, page: Page):
        super().__init__(page)
        self.username_input = self.page.locator('input[name="username"]')
        self.login_button = self.page.get_by_role("button", name="Log In")
        self.password_input = self.page.locator('input[name="password"]')

    def submit_identifier(self, email_or_username: str) -> None:
        self.username_input.fill(email_or_username)
        expect(self.login_button).to_be_enabled()
        self.login_button.click()

    def expect_email_not_registered_modal(self) -> "EmailNotRegisteredModal":
        """TC-WEB-003."""
        modal = EmailNotRegisteredModal(self.page)
        expect(modal.heading).to_be_visible()
        return modal

    def submit_password(self, password: str) -> None:
        self.password_input.fill(password)
        self.login_button.click()

    def expect_incorrect_password_error(self) -> None:
        """TC-WEB-002. A wrong password redirects back to the identifier screen - the
        password field is gone (not just cleared) and the username field shows again."""
        error_container = self.page.get_by_text("Incorrect password", exact=False).locator(
            "xpath=.."
        )
        expect(error_container).to_have_text("Incorrect password")
        expect(self.password_input).not_to_be_visible()
        expect(self.username_input).to_be_visible()


class DashboardPage(BasePage):
    """Landed on after a successful login ("Welcome Back," + "Companies" nav link)."""

    def __init__(self, page: Page):
        super().__init__(page)
        self.welcome_greeting = page.get_by_text("Welcome Back,")
        self.companies_nav_link = page.get_by_role("link", name="Companies")


class EmailNotRegisteredModal(BasePage):
    def __init__(self, page: Page):
        super().__init__(page)
        self.heading = page.get_by_text("Email Not Registered", exact=True)
        self.body_text = page.get_by_text(
            "You can continue by creating new account with this email", exact=True
        )
        self.edit_button = page.get_by_role("button", name="Edit")
        self.yes_register_button = page.get_by_role("button", name="Yes, Register")

    def click_edit(self) -> LoginPage:
        """Returns to the identifier screen without registering anything - the
        previously-typed value is preserved."""
        self.edit_button.click()
        return LoginPage(self.page)
