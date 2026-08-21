# eDOT QA Automation — Take-Home (V4)

Status: **work in progress** — this README is a living document, filled in as each phase lands.
See `claude/phase1-test-case-design-notes.md`-equivalent notes for the full change history
during design (kept alongside this repo during development).

## What's here

- `eDOT_QA_Automation_TestCases.xlsx` — Phase 1 manual test cases (web + mobile), one row per
  step, with Assertion Tier and cross-references to the automation below.
- `web/` — Phase 2A: Playwright + Pytest suite for eSuite (esuite.edot.id).
- `mobile/` — Phase 2B: Maestro flows + Pytest wrapper for eWork SFA.
- `ai/` — Phase 3: AI-generated test data (3A) and AI failure triage (3B).
- `allure-results/` / an Allure report — evidence of execution (see "Evidence" below).

## Setup

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
playwright install chromium
cp .env.example .env   # fill in real values — .env is gitignored, never commit it
```

Mobile suite additionally requires:
- Maestro CLI (macOS/Linux, or Windows via WSL) — verify with `maestro --version`.
- An Android emulator or physical device visible to `adb devices`, with eWork SFA installed
  (Google Play Store).

Allure report:
```bash
# after a pytest run (writes to allure-results/ per pytest.ini)
allure generate allure-results -o allure-report --clean
allure open allure-report
```

## Running the suites

- `pytest web/tests` — web suite only.
- `pytest mobile/tests` — mobile suite only (needs Maestro CLI + a real device/emulator with
  eWork SFA installed and logged out — see "Setup" above). Every mobile test skips cleanly
  with a clear message if Maestro or a device isn't detected, instead of failing with a raw
  subprocess error.
- `pytest` — both, into the same `allure-results/` directory.
- `MAESTRO_RECORD=1 pytest mobile/tests` — also captures a screen recording per flow via
  `maestro record` and attaches it to Allure (off by default — it roughly doubles run time).

### Mobile suite design (Phase 2B)

- One YAML flow per TC-MOB case under `mobile/flows/`, invoked by
  `mobile/tests/test_mobile_suite.py` via `maestro test <flow> -e KEY=VALUE ...` — flows are
  the source of truth for the UI interaction; pytest only orchestrates and reports.
- The login form-fill is factored into `mobile/flows/subflows/enter_login_credentials.yaml`
  (no assertion — reused by every login test), and `subflows/login_success.yaml` wraps it
  with the dashboard assertion, reused as-is for TC-MOB-001 and as the "already logged in"
  precondition for TC-MOB-004/005.
- Credentials and test data are passed in as env vars (`-e`), sourced from `.env` — never
  hardcoded in a flow file.
- **This sandbox has no Android emulator/adb device**, so these flows were authored from the
  confirmed screenshots and the Phase 1 test case steps, not verified against a live
  `maestro hierarchy`/`maestro studio` dump. Two known gaps, both commented in the YAML
  itself rather than hidden:
  - `enter_login_credentials.yaml` and every field-fill use `text:` selectors (label text),
    the brief's 3rd-priority tier (id → id regex → **text** → accessibilityText → composite
    → point) — no real resource-ids could be captured without a device.
  - `tc_mob_004_create_customer.yaml`'s Documents step (camera capture) and Approval
    Signature step (drawn signature) are UNVERIFIED — Maestro has no native "draw"
    primitive, so the signature is approximated with a swipe gesture, and the camera
    shutter's `id` is a placeholder.
  - **Before this suite counts as real evidence**: run `maestro studio` against a real
    device once, replace the flagged selectors, then run for real and capture the Allure
    report from that run.

## Known issues / fallbacks (read before running)

- **Company User creation fails with HTTP 500** when creating a Company User for a
  newly-created company (`{"status":500,"message":"error in account center","data":null}`).
  This blocks the "preferred" web→mobile data handoff described in the brief. The mobile
  suite defaults to the brief's fallback credentials (Company ID `5049209`, user
  `salesmanqaauto`) instead. The web suite still *attempts* the real Company User creation
  first, to show the attempt is genuine rather than skipped, and documents the failure.
  Fallback usage is disclosed here per the brief's instruction.
- eWork SFA's Android package id is `id.edot.ework` (confirmed via its Google Play Store
  listing, since this sandbox has no device to read it from `adb shell dumpsys` — see
  `mobile/flows/*.yaml`'s `appId:`).
- TODO: any other known-issue notes discovered while building the automation (distinct from
  the Phase 1 manual-testing findings, which live in the internal bug-findings log).

## Non-negotiables (from the brief, kept honest here)

- No credentials or API keys are committed — `.env` is gitignored; `.env.example` documents
  the shape only.
- No assertion was weakened, skipped, or had its expected value changed to make the suite
  green. A failing test stays failing.
- Test data created during runs is cleaned up (see TC-WEB-011 delete/cleanup step) — this is
  a shared environment.

## AI usage

See `AI_USAGE.md`.
