#!/usr/bin/env python3
"""
Builds the manual Test Case Design deliverable for the eDOT QA Automation
Engineer take-home test (Phase 1).

Layout: one row PER STEP. Each test case can span several rows; Test Case ID,
Title/Description, Precondition, Assertion Tier and Status are merged down the
case's row range, while Step #, Test Steps, Test Data and Expected Result vary
per row so every step carries its own expected result.

Sheets:
  - Cover        : project info + GitHub repo link placeholder
  - Web - eSuite : test cases for scenarios 1-3
  - Mobile - eWork SFA : test cases for scenarios 4-5
"""

import openpyxl
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.utils import get_column_letter

FONT_NAME = "Arial"

HEADER_FILL = PatternFill("solid", fgColor="1F4E78")
HEADER_FONT = Font(name=FONT_NAME, size=10, bold=True, color="FFFFFF")

TIER_FILLS = {
    "Tier 1": PatternFill("solid", fgColor="D9EAD3"),
    "Tier 2": PatternFill("solid", fgColor="CFE2F3"),
    "Negative": PatternFill("solid", fgColor="F4CCCC"),
}

THIN = Side(style="thin", color="B7B7B7")
THICK = Side(style="medium", color="595959")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)

# Column order keeps all 8 columns required by the brief, in the same
# relative order, with "Step #" inserted for per-step granularity.
COLUMNS = [
    ("Test Case ID", 14),
    ("Title / Description", 24),
    ("Precondition", 26),
    ("Step #", 7),
    ("Test Steps", 36),
    ("Test Data (exact values)", 30),
    ("Expected Result", 34),
    ("Assertion Tier", 12),
    ("Status", 10),
]
N_COLS = len(COLUMNS)
CASE_MERGE_COLS = [1, 2, 3, 8, 9]  # Test Case ID, Title, Precondition, Tier, Status
STEP_COLS = [4, 5, 6, 7]  # Step #, Test Steps, Test Data, Expected Result


def style_header(ws):
    for col_idx, (title, width) in enumerate(COLUMNS, start=1):
        cell = ws.cell(row=1, column=col_idx, value=title)
        cell.font = HEADER_FONT
        cell.fill = HEADER_FILL
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = BORDER
        ws.column_dimensions[get_column_letter(col_idx)].width = width
    ws.row_dimensions[1].height = 26
    ws.freeze_panes = "A2"


def case(tc_id, title, precondition, tier, steps, status=""):
    """steps: list of (step_text, test_data, expected_result) tuples."""
    return {
        "id": tc_id,
        "title": title,
        "precondition": precondition,
        "tier": tier,
        "status": status,
        "steps": steps,
    }


def write_cases(ws, cases):
    r = 2
    for tc in cases:
        first_row = r
        n = len(tc["steps"])
        last_row = r + n - 1

        for i, (step_text, step_data, step_expected) in enumerate(tc["steps"], start=1):
            row = first_row + i - 1
            ws.cell(row=row, column=4, value=i)
            ws.cell(row=row, column=5, value=step_text)
            ws.cell(row=row, column=6, value=step_data)
            ws.cell(row=row, column=7, value=step_expected)
            for c in STEP_COLS:
                cell = ws.cell(row=row, column=c)
                cell.font = Font(name=FONT_NAME, size=10)
                align = "center" if c == 4 else "left"
                cell.alignment = Alignment(horizontal=align, vertical="top", wrap_text=True)
                cell.border = BORDER
            ws.row_dimensions[row].height = 46

        # Case-level columns: write once on the anchor row, then merge down.
        ws.cell(row=first_row, column=1, value=tc["id"])
        ws.cell(row=first_row, column=2, value=tc["title"])
        ws.cell(row=first_row, column=3, value=tc["precondition"])
        ws.cell(row=first_row, column=8, value=tc["tier"])
        ws.cell(row=first_row, column=9, value=tc["status"])

        for c in CASE_MERGE_COLS:
            cell = ws.cell(row=first_row, column=c)
            cell.font = Font(name=FONT_NAME, size=10, bold=(c == 1))
            cell.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
            cell.border = BORDER
            if n > 1:
                ws.merge_cells(start_row=first_row, start_column=c, end_row=last_row, end_column=c)
                # Border every cell in the merged range so gridlines stay visible.
                for row in range(first_row, last_row + 1):
                    ws.cell(row=row, column=c).border = BORDER

        tier_fill = TIER_FILLS.get(tc["tier"])
        if tier_fill:
            for row in range(first_row, last_row + 1):
                ws.cell(row=row, column=8).fill = tier_fill

        # Thicker separator under the last row of this case.
        for c in range(1, N_COLS + 1):
            cell = ws.cell(row=last_row, column=c)
            b = cell.border
            cell.border = Border(left=b.left, right=b.right, top=b.top, bottom=THICK)

        r = last_row + 1

    ws.auto_filter.ref = f"A1:{get_column_letter(N_COLS)}{r - 1}"


# ---------------------------------------------------------------------------
# WEB - eSuite
# ---------------------------------------------------------------------------
COMPANY_DATA = (
    "Company Name: PT Nusantara Trading Indonesia\n"
    "Email: contact@nusantaratrading.co.id\nPhone: 081234567890\n"
    "Industry Type: Retail\nCompany Type: Importer/Exporter\nLanguage: Indonesia\n"
    "Street Address: Jl. Sudirman No. 45\nCountry: Indonesia\nProvince: DKI Jakarta\n"
    "City: Jakarta Selatan\nDistrict: Kebayoran Baru\nSub District: Senayan\n"
    "Postal Code: 12190 (auto-filled)"
)

WEB_CASES = [
    case(
        "TC-WEB-001",
        "Login to eSuite with valid credentials",
        "Browser open. Account it.qa@edot.id exists, is active and not locked.",
        "Tier 1",
        [
            (
                "Navigate to https://esuite.edot.id",
                "URL: https://esuite.edot.id",
                "Redirected to the eDOT Account Center \"Sign In\" page with a "
                "\"Use Email or Username\" button visible.",
            ),
            (
                "Click \"Use Email or Username\"",
                "",
                "\"Login With Email or Username\" screen is shown with an "
                "email/username input field; \"Log In\" is disabled until text is entered.",
            ),
            (
                "Enter the email and submit",
                "Email: it.qa@edot.id",
                "Screen advances to the password step, showing a \"Hi, <name>\" "
                "greeting with the entered email and an \"Edit\" link, plus a Password field.",
            ),
            (
                "Enter the password and click \"Log In\"",
                "Password: it.QA2025",
                "Login succeeds and the browser is redirected from the Account "
                "Center back to https://esuite.edot.id.",
            ),
            (
                "Observe the landed page",
                "",
                "eSuite dashboard is displayed; greeting text \"Welcome Back,\" "
                "is visible above the active company name.",
            ),
        ],
    ),
    case(
        "TC-WEB-002",
        "Login fails with a valid email but wrong password",
        "Same as TC-WEB-001. Account it.qa@edot.id exists.",
        "Negative",
        [
            (
                "Navigate to https://esuite.edot.id and click \"Use Email or Username\"",
                "",
                "Email/username input screen is shown.",
            ),
            (
                "Enter the valid email and submit",
                "Email: it.qa@edot.id",
                "Password step is shown with the \"Hi, <name>\" greeting.",
            ),
            (
                "Enter an incorrect password and click \"Log In\"",
                "Password: WrongPass123!",
                "Login is rejected. The password screen shows \"Incorrect "
                "password\" (a dynamic request-id/hash may be appended, e.g. "
                "\"(0b505168141d47a15dc0e2856d617e49)\" — assert on the fixed "
                "\"Incorrect password\" prefix, not the full string, since the id "
                "changes per attempt). User stays on the password screen and is "
                "NOT redirected to the dashboard.",
            ),
        ],
    ),
    case(
        "TC-WEB-003",
        "Login fails with an unregistered email",
        "Browser open. Email below is not a registered account.",
        "Negative",
        [
            (
                "Navigate to https://esuite.edot.id and click \"Use Email or Username\"",
                "",
                "Email/username input screen is shown.",
            ),
            (
                "Enter an unregistered email and submit",
                "Email: notregistered_qa@edot.id",
                "An \"Email Not Registered\" modal appears — NOT an inline error "
                "— showing the entered email, the message \"You can continue by "
                "creating new account with this email\", and \"Edit\" / \"Yes, "
                "Register\" buttons. User is NOT advanced to the password screen.",
            ),
            (
                "Click \"Edit\" (do not proceed with registration)",
                "",
                "Modal closes and user returns to the email input screen. No new "
                "account is created for this email — confirms the "
                "unregistered-email signal does not silently auto-provision an account.",
            ),
        ],
    ),
    case(
        "TC-WEB-004",
        "\"Next\" stays disabled while Register Company Step 1 is incomplete",
        "Logged in as it.qa@edot.id. On Companies page. Note: the address "
        "cascade's field labels are country-dependent — Country=Indonesia "
        "(this suite's standard) shows Province→City→District→Sub District, "
        "while e.g. Malaysia shows State→City→Location instead — so "
        "automation locators must target field position/attributes, not "
        "these label strings.",
        "Tier 1",
        [
            (
                "Go to Companies → click \"+ Add Company\"",
                "",
                "Step 1/3 \"Register Company\" form is displayed; \"Next\" is disabled.",
            ),
            (
                "Fill Email, Phone, Industry Type, Company Type, Language, Street "
                "Address and the full address cascade Country→Province→City→"
                "District→Sub District; leave Company Name blank; leave the "
                "optional \"Sub-Domain Website\" field blank too",
                "Email: aicompany.qa@nusantara.co.id\nPhone: 081234567890\n"
                "Industry Type: Retail\nCompany Type: Importer/Exporter\n"
                "Language: Indonesia\nStreet Address: Jl. Sudirman No. 45\n"
                "Country: Indonesia\nProvince: DKI Jakarta\nCity: Jakarta Selatan\n"
                "District: Kebayoran Baru\nSub District: Senayan\n"
                "Sub-Domain Website: left blank (no required marker observed)",
                "Postal Code auto-fills (e.g. \"12190\"), but \"Next\" remains "
                "disabled because Company Name is still empty. Leaving the "
                "optional Sub-Domain Website field blank does not by itself "
                "block Next.",
            ),
            (
                "Fill Company Name",
                "Company Name: PT Nusantara Trading Indonesia (Test)",
                "\"Next\" becomes enabled now that every required Step 1 field, "
                "including the full address cascade, is valid.",
            ),
        ],
    ),
    case(
        "TC-WEB-005",
        "Postal Code auto-populates and becomes read-only once Sub District is selected",
        "Logged in as it.qa@edot.id. On Register Company Step 1/3, Country set "
        "to Indonesia (this suite's standard — see the note on TC-WEB-004 about "
        "other countries using different cascade labels/depth).",
        "Tier 1",
        [
            (
                "Fill Company Name, Email, Phone, Industry Type, Company Type, "
                "Language, Street Address, and the cascade Country→Province→City→District",
                "Country: Indonesia\nProvince: DKI Jakarta\nCity: Jakarta Selatan\n"
                "District: Kebayoran Baru",
                "All fields accept the input; Postal Code is still empty and "
                "Sub District is not yet selected.",
            ),
            (
                "Select a value for Sub District",
                "Sub District: Senayan",
                "Postal Code immediately auto-fills with the value tied to that "
                "Sub District (e.g. \"12190\").",
            ),
            (
                "Attempt to click into / type in the Postal Code field",
                "",
                "Postal Code field is read-only — it cannot be manually edited.",
            ),
        ],
    ),
    case(
        "TC-WEB-006",
        "\"Register\" on Step 3 (Create Your Branch) stays disabled until Agree to Policy is checked",
        "Logged in. Step 1 \"Register Company\" and Step 2 \"Register Legal\" "
        "(document left empty, optional) completed. On Step 3/3 \"Create Your "
        "Branch\"; Branch Name defaults to \"Headquarter\" and the address "
        "fields are EMPTY by default.",
        "Tier 1",
        [
            (
                "Observe the Step 3 default state",
                "",
                "Street Address and the address cascade are empty; the shortcut "
                "button reads \"Fill in with the same data from the Company "
                "records\"; \"Register\" is disabled.",
            ),
            (
                "Click \"Fill in with the same data from the Company records\"",
                "",
                "Street Address and the address cascade auto-fill with the same "
                "values entered for the company in Step 1; the shortcut button "
                "now reads \"Reset\" (to clear the fields back to empty); "
                "\"Register\" remains disabled because \"Agree to Policy and "
                "Terms and Conditions\" is still unchecked.",
            ),
            (
                "Check the \"Agree to Policy and Terms and Conditions\" checkbox",
                "",
                "\"Register\" becomes enabled immediately.",
            ),
        ],
    ),
    case(
        "TC-WEB-007",
        "Attach a legal document on Step 2 (Register Legal) and verify it is saved",
        "Logged in as it.qa@edot.id. On the Register Company wizard, Step 2/3 "
        "\"Register Legal\" (the document is optional; this case deliberately "
        "exercises the upload path).",
        "Tier 2",
        [
            (
                "Click \"+ Add Document\"",
                "",
                "\"Add Legal Document\" modal opens with a \"Legal Document\" "
                "type dropdown (e.g. \"Identification Card\", \"Business "
                "Document\") and a \"Document File\" upload control, plus "
                "\"Cancel\"/\"Submit Document\" buttons.",
            ),
            (
                "Select a Legal Document type and upload a file via "
                "\"Upload File Document\"",
                "Legal Document: Identification Card\n"
                "Document File: sample image/PDF file",
                "The selected file is listed against that row with its "
                "filename shown. (Note: manual exploration on 2026-08-21 saw "
                "one attempt fail with a \"Failed Upload Document\" banner and "
                "succeed on retry with the same file — the exact trigger, e.g. "
                "file type/size, was not confirmed; retry with a different "
                "file if this happens.)",
            ),
            (
                "Click \"Submit Document\"",
                "",
                "A \"Success Upload Document\" confirmation is shown, the "
                "modal closes, and Step 2/3 \"Register Legal\" now lists the "
                "document (type + filename) under \"Legal Document (optional)\".",
            ),
            (
                "Complete Step 3 and finish company creation (see TC-WEB-008), "
                "then open the created company's \"Legal\" section from "
                "Companies → Manage",
                "",
                "TIER 2 ASSERTION: the same legal document (type + filename) "
                "attached in this case is present under the company's "
                "\"Legal\" section — assert the record itself, not only the "
                "earlier \"Success Upload Document\" toast.",
            ),
        ],
    ),
    case(
        "TC-WEB-008",
        "Create a new company end-to-end via the 3-step Register Company wizard",
        "Logged in as it.qa@edot.id. No existing company uses the test company "
        "name (shared environment).",
        "Tier 2",
        [
            (
                "Go to Companies → \"+ Add Company\"",
                "",
                "Step 1/3 \"Register Company\" form is displayed.",
            ),
            (
                "Fill all Step 1 fields: Company Name, Email, Phone, Industry "
                "Type, Company Type, Language, Street Address, and the "
                "Country→Province→City→District→Sub District cascade",
                COMPANY_DATA
                + "\n(Automated run uses AI-generated equivalent data, see "
                "Phase 3A / AI_USAGE.md)",
                "Postal Code auto-fills to 12190; \"Next\" becomes enabled.",
            ),
            (
                "Click \"Next\"",
                "",
                "Wizard advances to Step 2/3 \"Register Legal\".",
            ),
            (
                "Leave the optional Legal Document empty and click \"Next\"",
                "",
                "Wizard advances to Step 3/3 \"Create Your Branch\" without "
                "requiring a document.",
            ),
            (
                "Complete Branch Name (default \"Headquarter\"), click \"Fill "
                "in with the same data from the Company records\" to copy "
                "Street Address and the address cascade from the company "
                "data, then check \"Agree to Policy and Terms and Conditions\"",
                "Branch Name: Headquarter\n(address auto-filled via the \"Fill "
                "in with the same data from the Company records\" shortcut)",
                "\"Register\" button becomes enabled.",
            ),
            (
                "Click \"Register\"",
                "",
                "A success confirmation is shown and the wizard closes.",
            ),
            (
                "Go to Companies → Manage and search for the company by name",
                "Search text: PT Nusantara Trading Indonesia",
                "TIER 2 ASSERTION: the company record exists in the list under "
                "the exact name entered — assert the record itself, not only "
                "the earlier success toast.",
            ),
        ],
    ),
    case(
        "TC-WEB-009",
        "Create company rejects an invalid email format",
        "Logged in as it.qa@edot.id. On the Register Company wizard, Step 1/3.",
        "Negative",
        [
            (
                "Fill all Step 1 fields validly except Email",
                "(all fields valid except Email — see TC-WEB-008 for values)",
                "Fields accept the input.",
            ),
            (
                "Enter an invalid email format in the Email field",
                "Email: invalid-email-format",
                "A field-specific validation error is shown next to Email (e.g. "
                "\"Enter a valid email address\"); \"Next\" remains disabled.",
            ),
        ],
    ),
    case(
        "TC-WEB-010",
        "Company detail view matches the data entered at creation (field by field)",
        "Company from TC-WEB-008 exists and has not been deleted yet.",
        "Tier 2",
        [
            (
                "Go to Companies → Manage",
                "",
                "Company list is displayed.",
            ),
            (
                "Locate the created company (search/filter by name)",
                "Search text: PT Nusantara Trading Indonesia",
                "The company appears in the filtered list.",
            ),
            (
                "Open its detail/edit view (Profile Account tab)",
                "",
                "Detail page loads showing the company's fields (Company "
                "Details section).",
            ),
            (
                "Compare Company Name, Industry Type, Company Type, Street "
                "Address, Email and Phone against the values entered at creation",
                "Expected values = data entered in TC-WEB-008",
                "TIER 2 ASSERTION: Company Name, Industry Type, Company Type, "
                "Street Address, Email and Phone are each exactly equal to the "
                "value entered at creation. Any mismatch on a single field "
                "fails this case.",
            ),
            (
                "Specifically check the Postal Code field",
                "Expected value: 12190 (entered at creation)",
                "TIER 2 ASSERTION: Postal Code should read \"12190\". Manual "
                "exploration on 2026-08-21 found this field showing empty/"
                "placeholder instead of the created value on the Manage/edit "
                "page — flag as a candidate product defect if reproduced "
                "(capture the field state as evidence and route it through "
                "the Phase 3B triage rather than silently passing or "
                "adjusting the expected value).",
            ),
        ],
    ),
    case(
        "TC-WEB-011",
        "Delete the created company (environment cleanup)",
        "Company from TC-WEB-008/010 still exists. This is the last step of the run.",
        "Tier 2",
        [
            (
                "Go to Companies → Manage and select the company created in "
                "TC-WEB-008, then choose Delete",
                "Company Name: PT Nusantara Trading Indonesia",
                "A \"Confirmation Delete\" modal appears with a warning about "
                "losing related data and an unchecked \"I understand & agree "
                "to delete\" checkbox; \"Confirm\" is disabled.",
            ),
            (
                "Check \"I understand & agree to delete\"",
                "",
                "\"Confirm\" becomes enabled.",
            ),
            (
                "Click \"Confirm\"",
                "",
                "A success confirmation/toast is shown.",
            ),
            (
                "Search for the company by name again",
                "Search text: PT Nusantara Trading Indonesia",
                "TIER 2 ASSERTION: the company no longer appears in the list — "
                "assert the record is gone, not just the confirmation toast.",
            ),
        ],
    ),
]

# ---------------------------------------------------------------------------
# Mobile - eWork SFA
# ---------------------------------------------------------------------------
MOBILE_CASES = [
    case(
        "TC-MOB-001",
        "Login to eWork SFA using the provided fallback company credentials",
        "eWork SFA installed on an emulator/device visible to adb. NOTE: the "
        "preferred flow (login with the company created in TC-WEB-008) is "
        "currently BLOCKED — creating a Company User for a newly-created "
        "company fails with HTTP 500 (\"error in account center\"; see "
        "bug-findings-log). Because of this confirmed backend blocker, this "
        "test case uses the fallback credentials provided in the brief as "
        "the default/primary login path, and this fallback usage is "
        "documented in README.md as instructed. If the Company User bug is "
        "fixed before submission, re-run this case against the TC-WEB-008 "
        "company instead.",
        "Tier 1",
        [
            (
                "Launch the eWork SFA app",
                "",
                "Login screen is displayed with Company ID, Username and "
                "Password fields.",
            ),
            (
                "Enter Company ID",
                "Company ID: 5049209",
                "Field accepts the input.",
            ),
            (
                "Enter Username and Password",
                "Username: salesmanqaauto\nPassword: it.QA2025",
                "Fields accept the input.",
            ),
            (
                "Tap \"Login\"",
                "",
                "App navigates to the dashboard/home screen. Verified elements "
                "visible: the Today/This Month target-actual-gap table "
                "(Revenue/EC/IPT), and the menu grid including \"New Customer\", "
                "\"Attendance\", \"Store Visit\", \"Task & Notes\", \"Master "
                "Outlet\" and \"Master Product\" tiles.",
            ),
        ],
    ),
    case(
        "TC-MOB-002",
        "Login fails with an incorrect password",
        "eWork SFA installed. Valid Company ID and Username available. Confirmed "
        "by manual testing on 2026-08-21.",
        "Negative",
        [
            (
                "Launch the app and enter a valid Company ID and Username",
                "Company ID: <same as TC-MOB-001>\nUsername: salesmanqaauto",
                "Fields accept the input.",
            ),
            (
                "Enter an incorrect password and tap \"Login\"",
                "Password: WrongPass123",
                "An \"Oops\" modal is displayed with the message \"Wrong login "
                "combination\" and an \"OK\" button. Login is blocked and the "
                "dashboard is not reached. User remains on the login screen. "
                "(Exact text verified via manual reproduction; distinct from "
                "the wrong-Company-ID message in TC-MOB-003 and the "
                "wrong-username message in TC-MOB-006 — do not conflate them.)",
            ),
        ],
    ),
    case(
        "TC-MOB-003",
        "Login fails with a non-existent Company ID",
        "eWork SFA installed. Confirmed by manual testing on 2026-08-21.",
        "Negative",
        [
            (
                "Launch the app and enter a Company ID that does not exist",
                "Company ID: 50492099",
                "Field accepts the input.",
            ),
            (
                "Enter Username and Password, then tap \"Login\"",
                "Username: salesmanqaauto\nPassword: it.QA2025",
                "TIER-CONFIRMED ERROR: an \"Oops\" modal is displayed with the "
                "message \"Failed to login. Please contact Sales Admin.\" and an "
                "\"OK\" button. Login is blocked and the dashboard is not reached. "
                "(Exact text verified via manual reproduction; assert on this "
                "exact string, not a generic \"invalid credentials\" message.)",
            ),
        ],
    ),
    case(
        "TC-MOB-004",
        "Create a customer with valid data (New Customer Registration, 3-step wizard)",
        "Logged in to eWork SFA with a valid, active company account (TC-MOB-001). "
        "On the Dashboard, tap the \"New Customer\" tile to reach \"New Customer "
        "List\". NOTE: submission is offline-first — the app shows \"Data Saved "
        "Successfully... will be automatically uploaded when an internet "
        "connection is available\", so this case assumes the device is online "
        "(confirmed by manual testing on 2026-08-21: the new customer appeared "
        "in the list immediately, with no observed sync delay). If run offline, "
        "add a wait/poll before the final assertion.",
        "Tier 2",
        [
            (
                "On \"New Customer List\", tap \"+ New Customer Registration\"",
                "",
                "Registration wizard opens on Step 1 \"Basic\", showing Store "
                "Information and Sales Information sections.",
            ),
            (
                "Fill in Store Information",
                "Outlet Name: Gotham QA Store\nPersonal/Outlet Phone No: "
                "+62 82123456789\nContact Person: Batman QA\n(Outlet e-mail is "
                "optional — left blank in this run)\n(Automated run uses "
                "AI-generated equivalent data, see Phase 3A / AI_USAGE.md)",
                "Fields accept the entered values.",
            ),
            (
                "Fill in Sales Information and tap \"Continue\"",
                "Channel Type: Modern Trade (MT)\nCustomer Type: Semi Grosir\n"
                "Pricelist: Default",
                "\"Continue\" becomes enabled once Channel Type and Customer "
                "Type are selected; wizard advances to Step 2 \"Locations\".",
            ),
            (
                "On \"Locations\", choose Address Type, set the pin (or use "
                "\"Use my current location\"), fill Address, then the "
                "Province/City/District/Sub District/Postal Code cascade, "
                "then tap \"Continue\"",
                "Address Type: Outlet\nAddress: Jl. Banjar Sari\nProvince: "
                "DKI Jakarta\nCity: Jakarta Selatan\nDistrict: Kebayoran Baru\n"
                "Sub District: Senayan\nPostal Code: 12190",
                "Cascade dropdowns populate consistently with the selected "
                "Province (same country-dependent cascade behavior as the web "
                "suite — see TC-WEB-004/005). Wizard advances to Step 3 "
                "\"Documents\".",
            ),
            (
                "On \"Documents\", enter the KTP number and attach a photo",
                "KTP: 3273010101990001",
                "Camera-permission prompt (\"Allow eWork SFA to access the "
                "camera and record images\") is granted; a photo thumbnail is "
                "attached; the KTP field accepts the input.",
            ),
            (
                "In the \"Approval Signature\" modal, draw a signature and "
                "tap \"Register\"",
                "",
                "\"Register\" is disabled while the signature pad is empty and "
                "becomes enabled only once a signature is drawn.",
            ),
            (
                "Confirm the \"Are you sure to save this customer data?\" "
                "prompt by tapping \"Yes\"",
                "",
                "\"Data Saved Successfully\" screen is shown, stating the "
                "registration is saved on-device and will auto-upload when "
                "online.",
            ),
            (
                "Return to \"New Customer List\" and open the \"Waiting for "
                "Approval\" filter",
                "",
                "TIER 2 ASSERTION: the newly created customer's card appears "
                "in the list with a system-generated Customer ID (CUST-xxxxx), "
                "a \"Waiting for Approval\" status badge, the exact Outlet Name "
                "entered above (\"Gotham QA Store\"), and a tag chip matching "
                "the selected Customer Type (\"Semi Grosir\") — assert these "
                "actual values, not only that the save succeeded.",
            ),
        ],
    ),
    case(
        "TC-MOB-005",
        "New Customer Registration blocks progress when a required field is missing "
        "(Outlet Name)",
        "Logged in to eWork SFA with a valid, active company account. On \"New "
        "Customer List\" → \"+ New Customer Registration\" → Step 1 \"Basic\". "
        "NOTE: the exact validation-error text (if any) has not yet been "
        "manually confirmed — this case currently asserts the \"Continue\" "
        "button's disabled state, mirroring the same disabled-until-valid "
        "pattern already confirmed on the Login \"Sign In\" button and the web "
        "Register/Next buttons. Re-verify and add the specific error text once "
        "reproduced, per the Phase 1 open-items note.",
        "Negative",
        [
            (
                "Leave \"Outlet Name\" blank; fill the remaining required "
                "Store Information and Sales Information fields",
                "Personal/Outlet Phone No: +62 82123456789\nContact Person: "
                "Batman QA\nChannel Type: Modern Trade (MT)\nCustomer Type: "
                "Semi Grosir",
                "Fields accept the input except Outlet Name, which remains "
                "empty (marked with a red asterisk as required).",
            ),
            (
                "Attempt to tap \"Continue\"",
                "",
                "\"Continue\" stays disabled (greyed out) and the wizard does "
                "not advance to Step 2 \"Locations\". No customer record is "
                "created.",
            ),
        ],
    ),
    case(
        "TC-MOB-006",
        "Login fails with a username that is not registered",
        "eWork SFA installed. Valid Company ID available. Confirmed by manual "
        "testing on 2026-08-21 as the third of three distinct login-failure "
        "messages (see TC-MOB-002 wrong password, TC-MOB-003 wrong Company ID).",
        "Negative",
        [
            (
                "Launch the app and enter a valid Company ID",
                "Company ID: <same as TC-MOB-001>",
                "Field accepts the input.",
            ),
            (
                "Enter a Username that is not registered for this Company ID, "
                "enter any password, and tap \"Login\"",
                "Username: not_a_real_user\nPassword: it.QA2025",
                "An \"Oops\" modal is displayed with the message \"Your Email, "
                "Phone Number or Username is not registered\" and an \"OK\" "
                "button. Login is blocked and the dashboard is not reached. "
                "(Exact text verified via manual reproduction; distinct from "
                "the wrong-password message in TC-MOB-002 and the "
                "wrong-Company-ID message in TC-MOB-003 — do not conflate them.)",
            ),
        ],
    ),
]


def build_cover(wb):
    ws = wb.active
    ws.title = "Cover"
    ws.column_dimensions["A"].width = 28
    ws.column_dimensions["B"].width = 80

    title = ws.cell(row=1, column=1, value="Take-Home Test - QA Automation Engineer (eDOT, V4)")
    title.font = Font(name=FONT_NAME, size=14, bold=True)
    ws.merge_cells("A1:B1")

    sub = ws.cell(row=2, column=1, value="Phase 1 - Manual Test Case Design")
    sub.font = Font(name=FONT_NAME, size=11, italic=True)
    ws.merge_cells("A2:B2")

    rows = [
        ("Candidate name", ""),
        ("Date", ""),
        ("GitHub repository link", "<< paste your GitHub repo URL here before submitting >>"),
        ("Web target", "https://esuite.edot.id"),
        ("Mobile app", "eWork SFA (Google Play Store)"),
        ("Sheets in this workbook", "Web - eSuite, Mobile - eWork SFA"),
        ("Sheet layout", "One row PER STEP. Test Case ID / Title / Precondition / "
                         "Assertion Tier / Status are merged down each case's row "
                         "range; Step #, Test Steps, Test Data and Expected Result "
                         "are given individually for every step."),
    ]
    r = 4
    for label, value in rows:
        lc = ws.cell(row=r, column=1, value=label)
        lc.font = Font(name=FONT_NAME, size=10, bold=True)
        vc = ws.cell(row=r, column=2, value=value)
        vc.font = Font(name=FONT_NAME, size=10)
        vc.alignment = Alignment(wrap_text=True, vertical="top")
        ws.row_dimensions[r].height = 30 if len(value) > 60 else 16
        r += 1

    r += 1
    legend_title = ws.cell(row=r, column=1, value="Assertion tier legend")
    legend_title.font = Font(name=FONT_NAME, size=10, bold=True)
    r += 1
    legend = [
        ("Tier 1", "Navigation / display only. Asserting the page or element is visible is enough."),
        ("Tier 2", "Creates, edits or deletes data. Assert the outcome AND the data itself "
                   "(the record exists and its values match what was entered). A success "
                   "toast alone is not sufficient. For delete, assert the record is gone; "
                   "for edit, assert the value changed."),
        ("Negative", "Assert the specific error message, not merely that the form is still open."),
    ]
    for tier, desc in legend:
        tc = ws.cell(row=r, column=1, value=tier)
        tc.font = Font(name=FONT_NAME, size=10, bold=True)
        tc.fill = TIER_FILLS.get(tier)
        dc = ws.cell(row=r, column=2, value=desc)
        dc.font = Font(name=FONT_NAME, size=10)
        dc.alignment = Alignment(wrap_text=True, vertical="top")
        ws.row_dimensions[r].height = 30
        r += 1

    r += 1
    note = ws.cell(
        row=r,
        column=1,
        value="Note: exact test data shown in the Web/Mobile sheets is a representative "
              "sample. The automated suite generates equivalent realistic Indonesian "
              "business data via the AI data-generation module (Phase 3A), validated "
              "against a schema, with a deterministic Faker fallback when no API key is "
              "present — see AI_USAGE.md in the repository.",
    )
    note.font = Font(name=FONT_NAME, size=9, italic=True, color="666666")
    note.alignment = Alignment(wrap_text=True, vertical="top")
    ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=2)
    ws.row_dimensions[r].height = 60
    r += 1

    r += 1
    note2 = ws.cell(
        row=r,
        column=1,
        value="UI verification note (updated 2026-08-21): the Register Company wizard's "
              "address cascade field is labelled \"Sub District\" in the live app (the "
              "take-home brief calls it \"Zone\"). Step 2/3 is \"Register Legal\" (an "
              "optional legal document upload) and Step 3/3 is \"Create Your Branch\" "
              "(optional branch info, pre-filled Branch Name \"Headquarter\"); Postal Code "
              "auto-fills and becomes read-only once Sub District is selected. Dropdown "
              "values for Industry Type / Company Type shown in this sheet (e.g. \"Retail\", "
              "\"Importer/Exporter\") are confirmed real options; the full option lists were "
              "not enumerated. Additional findings from a second walkthrough: (1) the "
              "address cascade's field LABELS are country-dependent — Country=Indonesia "
              "(this suite's standard) shows Province→City→District→Sub District, while "
              "e.g. Malaysia shows State→City→Location instead; locators must target "
              "stable attributes/position, not label text. (2) Step 1 also has an optional "
              "\"Sub-Domain Website\" field (suffix \".edot.id\", no required marker) — left "
              "blank throughout this suite. (3) Login with an unregistered email shows an "
              "\"Email Not Registered\" modal (\"You can continue by creating new account "
              "with this email\", Edit / \"Yes, Register\" buttons), not an inline error — "
              "see TC-WEB-003. (4) The \"Incorrect password\" error includes a dynamic "
              "request-id/hash suffix; assert on the fixed prefix only — see TC-WEB-002. "
              "(5) Step 3 \"Create Your Branch\" address fields are EMPTY by default; "
              "clicking \"Fill in with the same data from the Company records\" copies the "
              "company's address and the button then reads \"Reset\" — see TC-WEB-006/008. "
              "(6) Deleting a company requires checking \"I understand & agree to delete\" "
              "before \"Confirm\" is enabled — see TC-WEB-011.",
    )
    note2.font = Font(name=FONT_NAME, size=9, italic=True, color="666666")
    note2.alignment = Alignment(wrap_text=True, vertical="top")
    ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=2)
    ws.row_dimensions[r].height = 200
    r += 1

    r += 1
    note3 = ws.cell(
        row=r,
        column=1,
        value="Open items / assumptions to verify before automating (2026-08-21): the "
              "Manage/edit Company Details page showed Postal Code as empty/placeholder "
              "immediately after a company was created with Postal Code \"21700\" — "
              "TC-WEB-010 treats this as a CANDIDATE product defect to flag and re-verify, "
              "not a confirmed one. A \"Number of Employee\" field (e.g. \"5 - 20 "
              "Employees\") appears on the Manage/edit page but was not seen in the Step 1 "
              "creation form — unclear if it defaults automatically or was simply outside "
              "an earlier screenshot; not yet included in any assertion. The Legal Document "
              "upload modal was seen to show a \"Failed Upload Document\" state on one "
              "attempt and succeed on retry with the same file — the exact trigger (file "
              "type/size/missing type selection) was not confirmed; TC-WEB-007 notes this "
              "without asserting a specific negative behaviour.",
    )
    note3.font = Font(name=FONT_NAME, size=9, italic=True, color="666666")
    note3.alignment = Alignment(wrap_text=True, vertical="top")
    ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=2)
    ws.row_dimensions[r].height = 110


def main():
    wb = openpyxl.Workbook()
    build_cover(wb)

    ws_web = wb.create_sheet("Web - eSuite")
    style_header(ws_web)
    write_cases(ws_web, WEB_CASES)

    ws_mob = wb.create_sheet("Mobile - eWork SFA")
    style_header(ws_mob)
    write_cases(ws_mob, MOBILE_CASES)

    out_path = "eDOT_QA_Automation_TestCases.xlsx"
    wb.save(out_path)
    print(f"Saved {out_path}")


if __name__ == "__main__":
    main()
