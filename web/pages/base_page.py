"""
Shared helpers for eSuite Page Objects.

LOCATOR STRATEGY NOTE (read before adding a new Page Object)
--------------------------------------------------------------------------------------------
Confirmed via live DOM inspection on 2026-08-21 (Claude in Chrome, driving the real,
authenticated esuite.edot.id session) across the Register Company wizard, Company Detail,
Company User and Delete-confirmation screens: this application has NO `data-testid`, `id`,
or `name` attribute anywhere we inspected. Every field is a plain Tailwind-styled element.
The only stable, non-visible-text attributes present are:

  * `placeholder` on real `<input>` text fields (e.g. "Input Company Name", "Input Email",
    "Input Address") - a real DOM attribute, not rendered text, so we treat this as this
    app's practical "stable attribute" tier.
  * `role="combobox"` / `role="checkbox"` on the custom Radix-style dropdown/checkbox
    buttons this app uses everywhere instead of native `<select>`/`<input type=checkbox>` -
    combined with the button's accessible name (its current value/placeholder text, e.g.
    "Choose Industry Type"), this is tier-2 "role + accessible name".

So the locator priority actually achievable in this app, in order, is:
  1. role + accessible name  (`get_by_role("combobox"/"checkbox"/"button", name=...)`)
  2. placeholder             (`get_by_placeholder(...)`)
  3. visible text            (`get_by_text(...)`) - last resort, used only where 1-2 don't
     apply (e.g. a plain submit button whose only identity IS its visible label, or a
     dropdown option item - see note in `open_combobox_option` below about option-item
     locators being unverified/TODO).

`data-testid` (the brief's tier-1 priority) was not found ANYWHERE in this app - this is
stated once here rather than repeated as a comment on every individual locator.
"""
from __future__ import annotations

from playwright.sync_api import Page, Locator, expect


class BasePage:
    def __init__(self, page: Page):
        self.page = page

    def open_combobox_option(
        self,
        combobox_name: str,
        option_text: str,
        *,
        container: Locator | Page | None = None,
    ) -> None:
        """
        Click a `role="combobox"` button by its current accessible name (e.g.
        "Choose Industry Type", "Choose Province", "Choose Country") and select
        `option_text` from the list that opens.

        Some comboboxes (Province, City, District, Sub District, Postal Code, Legal
        Document type) open with an in-popup search box; others (Industry Type, Company
        Type, Language, Country) show their full option list immediately with no search
        box. Both cases are handled here: we type into the search box only if one actually
        appears.

        KNOWN APP BEHAVIOR to be aware of when calling this (see
        claude/bug-findings-log.md finding #1 in the design-notes project, reproduced live
        again during this DOM-inspection pass on 2026-08-21): Province, District and Sub
        District require an EXACT, full-string match in the search box - a partial string
        (e.g. "PAP" for "PAPUA") returns "No Data" even though the option is visible in the
        unfiltered list. City accepts partial, case-insensitive matches (e.g. "jakarta
        selatan" matches "JAKARTA SELATAN"). ALWAYS pass the option's full, exact text to
        this helper so it works reliably for every field, including the exact-match-only
        ones.

        TODO (not yet verified): the exact role/attribute of the option items themselves
        was not inspected - we select by their visible text (last resort, justified: no
        data-testid/role was found on any element in this app, consistent with everything
        else here). If this app later adds `role="option"` or similar, tighten this.
        """
        scope = container or self.page
        combobox = scope.get_by_role("combobox", name=combobox_name, exact=True)
        combobox.click()

        search_box = scope.get_by_placeholder("Search")
        try:
            expect(search_box).to_be_visible(timeout=1500)
            search_box.fill(option_text)
        except AssertionError:
            pass  # this combobox has no search box - the full list is already showing

        option = scope.get_by_text(option_text, exact=True).last
        expect(option).to_be_visible()
        option.click()

    def check_checkbox(self, label_or_name: str) -> None:
        """
        Check one of this app's custom `role="checkbox"` buttons (e.g. "Agree to our
        Policy and Terms and Conditions", "I understand & agree to delete"). These are NOT
        native `<input type="checkbox">` elements, so Playwright's `.check()` convenience
        method does not apply - we assert-then-click instead.
        """
        box = self.page.get_by_role("checkbox", name=label_or_name)
        if box.get_attribute("aria-checked") != "true":
            box.click()
