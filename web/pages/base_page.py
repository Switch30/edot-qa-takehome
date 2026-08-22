"""
Shared helpers for eSuite Page Objects.

Locator strategy: this app has no `data-testid`/`id`/`name` anywhere, so locators use, in
priority order: `get_by_placeholder` (real DOM attribute) > `get_by_role(..., name=...)` for
plain buttons/checkboxes > `get_by_role("combobox").filter(has_text=...)` for its custom
dropdowns > `get_by_text` as a last resort.

The combobox buttons carry `aria-haspopup="menu"`, which makes their computed accessible
*name* the empty string (confirmed via `page.accessibility.snapshot()` - the visible text is
exposed as `value`, not `name`). `get_by_role("combobox", name=...)` therefore never matches;
`.filter(has_text=...)` on the displayed text is the working alternative.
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
        Click a combobox by its current displayed text (see module docstring) and select
        `option_text` from the list that opens.

        Province, District and Sub District require an EXACT, full-string match in the
        search box - a partial string returns "No Data" even though the option is visible
        in the unfiltered list. Always pass the option's full, exact text.
        """
        scope = container or self.page
        combobox = scope.get_by_role("combobox").filter(has_text=combobox_name)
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

    def combobox_showing(self, value: str) -> Locator:
        """A `role=combobox` currently displaying `value` as its text (see module docstring
        on why `.filter(has_text=...)`, not `name=...`, is the working match). Used both to
        select a combobox by its placeholder/current text (`open_combobox_option`) and,
        after selection, to assert the new value actually stuck."""
        return self.page.get_by_role("combobox").filter(has_text=value)

    def text(self, value: str, *, exact: bool = True) -> Locator:
        """A plain text locator - last resort per this module's locator strategy, used for
        simple presence checks (a listed document name, a company card's name) that don't
        need a role/placeholder."""
        return self.page.get_by_text(value, exact=exact)

    def combobox_after_label(self, label_text: str) -> Locator:
        """The `role="combobox"` button immediately following a field's label span
        (`<span>Label*</span><button role="combobox">`). Use this instead of
        `combobox_showing` when the SELECTED value collides with another field's (e.g.
        Register Company Step 1's Language and Country can both show "Indonesia")."""
        return self.page.get_by_text(label_text, exact=False).first.locator(
            "xpath=following-sibling::button[1]"
        )

    def check_checkbox(self, label_or_name: str) -> None:
        """Check a `role="checkbox"` button by its accessible name (not a native
        `<input type="checkbox">`, so `.check()` doesn't apply)."""
        box = self.page.get_by_role("checkbox", name=label_or_name)
        self.check_checkbox_locator(box)

    def check_checkbox_locator(self, checkbox: Locator) -> None:
        """Same as `check_checkbox`, for callers with their own Locator (e.g. a checkbox
        with no accessible name, found without a name filter instead)."""
        if checkbox.get_attribute("aria-checked") != "true":
            checkbox.click()
