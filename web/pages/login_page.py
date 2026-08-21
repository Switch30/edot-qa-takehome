"""
Page Objects for the eSuite login flow.

**MAJOR FINDING (confirmed live, 2026-08-21):** login is NOT a form on esuite.edot.id
itself. Visiting esuite.edot.id while unauthenticated redirects (OIDC) to a completely
separate app/domain, **cronus.edot.id** ("eDOT Account Center", client_id=hermes-webapp,
redirect_uri=https://esuite.edot.id/callback). Unlike the Tailwind eSuite app (which has NO
data-testid/id/name anywhere - see base_page.py), this Account Center app DOES use real
`name` attributes on its form fields (`name="username"`, `name="password"`) - a genuinely
different, more standard frontend stack. This is priority tier 3 ("stable attribute") per
the brief and is more reliable than anything available in the main eSuite app itself.

Confirmed flow, screen by screen (walked live with a disposable, deliberately-unregistered
probe email - no real login was completed, since this session doesn't hold real account
credentials):

  1. `GET https://esuite.edot.id` (unauthenticated) -> redirects to cronus.edot.id, showing
     a "Sign In" screen with ONE method button, "Use Email or Username" (only method seen -
     may be the only one available, not confirmed there are others), and a "Create Account"
     link.
  2. Clicking that button reveals the actual step: heading "Login With Email or Username",
     a real `<input name="username" placeholder="Input Email or Username">`, and a "Log In"
     button (disabled until the field is non-empty).
  3. Submitting an EMAIL THAT ISN'T REGISTERED shows a modal (confirmed exact copy, live
     DOM + screenshot):
       Heading: "Email Not Registered"
       Body: "You can continue by creating new account with this email"
       (the submitted email is echoed in bold below that)
       Buttons: "Edit" (returns to step 2 with the value preserved - confirmed it does NOT
       silently register anything) / "Yes, Register".
     This is TC-WEB-003 exactly.

  4. **NOT CONFIRMED**: what a REGISTERED email's next step looks like (a password field,
     presumably) - avoided testing this live since it requires a real registered
     email/username and this session doesn't hold real login credentials for the account
     holder. A hidden `<input type="hidden" name="password">` was already present in the
     DOM at step 2 (before password is normally visible), suggesting the password field is
     likely revealed in-place on the same screen rather than a further redirect - TODO:
     confirm this and the "Incorrect password" error's exact copy (see TC-WEB-002) the next
     time a real login is run (e.g. the very first `pytest` run against a real account, or
     ask the user to confirm via one more screenshot).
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
        # TODO(verify): password field's real locator once a registered login is tested -
        # a hidden `input[name="password"]` exists in the DOM before this point, but its
        # visible state/placeholder after submitting a registered username was not
        # confirmed live.
        self.password_input = self.page.locator('input[name="password"]')

    def submit_identifier(self, email_or_username: str) -> None:
        self.username_input.fill(email_or_username)
        expect(self.login_button).to_be_enabled()
        self.login_button.click()

    def expect_email_not_registered_modal(self) -> "EmailNotRegisteredModal":
        """TC-WEB-003. See module docstring for the confirmed exact copy."""
        modal = EmailNotRegisteredModal(self.page)
        expect(modal.heading).to_be_visible()
        return modal

    def submit_password(self, password: str) -> None:
        """TODO(verify): unconfirmed - see module docstring point 4."""
        self.password_input.fill(password)
        self.login_button.click()

    def expect_incorrect_password_error(self) -> None:
        """
        TC-WEB-002. Confirmed only via an earlier screenshot (not this DOM-inspection
        pass): the error text includes a dynamic request-id/hash suffix, e.g.
        "...(0b505168141d47a15dc0e2856d617e49)" - assert on the fixed prefix only. Exact
        prefix text still not confirmed via DOM - verify before relying on this for a
        strict assertion.
        """
        expect(self.page.get_by_text("Incorrect password", exact=False)).to_be_visible()


class EmailNotRegisteredModal(BasePage):
    """
    Confirmed live + via screenshot, 2026-08-21. Exact copy:
      Heading: "Email Not Registered"
      Body: "You can continue by creating new account with this email"
      Buttons: "Edit", "Yes, Register"
    """

    def __init__(self, page: Page):
        super().__init__(page)
        self.heading = page.get_by_text("Email Not Registered", exact=True)
        self.body_text = page.get_by_text(
            "You can continue by creating new account with this email", exact=True
        )
        self.edit_button = page.get_by_role("button", name="Edit")
        self.yes_register_button = page.get_by_role("button", name="Yes, Register")

    def click_edit(self) -> LoginPage:
        """Confirmed live: returns to the identifier screen WITHOUT registering anything -
        the previously-typed value is preserved."""
        self.edit_button.click()
        return LoginPage(self.page)
