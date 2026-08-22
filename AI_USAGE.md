# AI Usage

## Which model, and why

Provider is Gemini (`AI_PROVIDER=gemini`), model `gemini-3.6-flash` by default - the only
provider this project actually has a subscription for, so it's the only one wired up (see
`ai/client.py`'s `_PROVIDERS`; `AI_MODEL` in `.env` overrides the default when set). Both
AI-touching jobs in this repo - generating a handful of structured JSON fields (3A) and
writing a 2-4 sentence narrative on top of an already-decided verdict (3B) - are short,
low-ambiguity, high-volume-relative-to-value tasks: they need to reliably return
well-formed JSON / a short grounded paragraph, fast and cheap, since 3A's generator runs on
every collection of the web/mobile test modules - not the deepest reasoning a frontier
model can do. `AI_PROVIDER`/`AI_MODEL` are read from `.env` at call time (see
`ai/client.py::get_client()`); the client sits behind an `AIClient` interface, so
`ai/data_generator.py`/`ai/triage.py` never touch a provider SDK directly - adding another
provider later means one more `AIClient` subclass and a `_PROVIDERS` entry, nothing else.
An unrecognized `AI_PROVIDER` (or one whose SDK isn't installed) is treated the same as no
API key at all - `_generate_via_ai`/`_ai_narrate` catch it and fall back, they never crash
the run over a `.env` misconfiguration.

## Where AI runs

- **While writing the tests**: AI assisted drafting the Playwright/Maestro code itself
  (page objects, flow YAML, test bodies) throughout Phase 2A/2B - every locator and every
  documented behavior in README "Known issues" was independently confirmed live against
  the real app before being encoded as an assertion, not accepted from the AI's own
  suggestion. AI-authored code that couldn't be verified live this way isn't shipped as an
  assertion; it's called out in README instead (see e.g. the Company Detail "Zone"/"Sub
  District" labeling note).
- **Before each relevant test (Phase 3A)**: `ai/data_generator.py`'s
  `generate_company_data()` / `generate_customer_data()` ask the model for the *free-text*
  fields only (company/outlet name, email local-part, phone digits, street address,
  contact person, KTP number) - see `ai/schemas.py`'s module docstring for why the
  dropdown-constrained fields (Industry Type, the Province/City/District/Sub District
  cascade, Channel Type, ...) are deliberately **not** AI-generated: an LLM has no
  reliable way to know which of Indonesia's thousands of sub-district names the app's
  cascading dropdown actually accepts, and a wrong guess fails the test on a
  locator-not-found, not on anything meaningful. Those fields instead come from
  `*_CONTEXT_POOL` in `ai/schemas.py`, a small set of combinations confirmed live against
  the real app (currently one entry per pool - see "Known limitations" below). Output is
  validated against Pydantic models before use; `web/tests/test_register_company.py`'s
  `COMPANY` dict and `mobile/tests/test_mobile_suite.py`'s `test_tc_mob_005_create_customer`
  both consume this, and both attach the data actually used - AI or Faker - to Allure via
  the `source:` line on the `*-test-data-used` attachment.
- **After the run (Phase 3B)**: `ai/triage.py` reads every `*-result.json` under
  `allure-results/` and, for each failed/broken test, runs a deterministic evidence-walk
  (fingerprint-matching the exception/message/attachment text, see `FINGERPRINTS` in that
  file) to propose one of `product_bug` / `environment_defect` / `script_defect` /
  `unknown`, plus a reproducibility read across every recorded attempt of that test (Allure
  results aren't cleared between runs here, so repeats are a real signal). If `AI_API_KEY`
  is set, the AI is asked only to write 2-4 plain sentences narrating the
  already-decided verdict for a human reviewer - never to pick or change the verdict
  itself. Run it with `python -m ai.triage` (writes `ai/triage_report.md` and prints to
  stdout; `--results-dir` / `--out` override the defaults).

## Exact prompts sent

**3A - company data** (`ai/data_generator.py::_COMPANY_PROMPT`):
```
Generate ONE realistic but entirely fictional Indonesian company profile, for QA test data
(not a real company). Return ONLY a JSON object, no prose, no markdown code fences, in
exactly this shape:

{
  "company_name": "<3-18 chars, may include a legal prefix like PT/CV/UD, letters/digits/spaces/&/'/- only>",
  "email_local": "<lowercase email local-part, letters/digits/dots only, must NOT contain '+'>",
  "phone_local": "<Indonesian mobile number WITHOUT the leading 0, digits only, starts with 8, 8-11 digits total>",
  "street_address": "<a plausible Indonesian street address, 5-100 chars>"
}

Constraints that matter and WILL be validated: company_name must be <= 18 characters
because a run-unique numeric suffix is appended afterwards and the real app silently
clears the whole field once it exceeds 30 characters total. email_local must never
contain '+' - the app's submit-time validation rejects it even though it's a valid
RFC 5321 address.
```
On a validation failure, the retry re-sends this prompt with the Pydantic error text
appended and "Return a corrected JSON object only." (see `_generate_via_ai`).

**3A - customer data** (`ai/data_generator.py::_CUSTOMER_PROMPT`): same shape and retry
mechanism, requesting `outlet_name`, `contact_person`, `email_local`, `phone_local`,
`street_address`, `ktp_number` (16 digits) for a fictional retail outlet/contact.

**3B - triage narration** (`ai/triage.py::_AI_NARRATION_PROMPT`):
```
You are writing a short, human-readable narrative for a QA triage report. A deterministic
rule-based system has ALREADY decided the verdict below - do not change it, do not propose
a different verdict, do not speculate beyond the evidence given. In 2-4 plain sentences,
explain what the evidence shows and why it's consistent with this verdict. If the evidence
is genuinely ambiguous, say so plainly instead of inventing certainty.

Test: {name}
Verdict (already decided - do not change it): {verdict}
Evidence:
{evidence}
```

## What happens when the AI is unavailable or returns something invalid

- **3A (test data)**: if `AI_API_KEY` is unset, the model's output isn't valid JSON, or it
  fails Pydantic validation after one retry-with-error-feedback, `_generate_via_ai` returns
  `None` and the caller falls back to a Faker (`Faker("id_ID")`)-backed generator that is
  hand-constrained to satisfy the exact same Pydantic models - the suite runs fully offline
  and in CI either way. Which path produced a given run's data (`"ai"` or `"faker"`) is
  attached to Allure alongside the data itself, never silent.
- **3B (triage)**: if `AI_API_KEY` is unset or the call raises, `_ai_narrate` returns `None`
  (or a `"(AI narration unavailable: ...)"` string on a call that started but failed) and
  the report is written and printed with the deterministic verdict/evidence/reproducibility
  sections intact - the narration line is simply omitted, it never blocks or replaces the
  report.

## What AI was deliberately not allowed to do, and why

- Never weakens, skips, or rewrites an assertion, never swallows a failure in try/except,
  never changes an expected value to match an actual result. A failing test stays failing -
  `ai/triage.py` is read-only over Allure results and test source, with no code path that
  writes back to either.
- In 3B, the AI never determines the verdict - `_classify()`'s deterministic fingerprint
  table does, before the AI is ever called. The AI's only job is narrating a verdict that's
  already fixed; the prompt says so explicitly, and the report labels its output
  "non-authoritative."
- In 3A, dropdown-constrained fields (location cascade, industry/company/channel/customer
  type) are never left to the AI to invent - see "Where AI runs" above. This isn't a
  guardrail against the AI behaving badly, it's a recognition that this is information the
  model can't reliably know (which exact administrative sub-district strings a specific
  internal app's cascading dropdown accepts) and guessing would produce a locator-not-found
  failure that looks like a bug but isn't.
- The triage verdict is a proposal for a human - it does not auto-file bugs, auto-retry
  tests, or auto-close anything.
- The API key is read from an environment variable only (`AI_API_KEY` in `.env`, gitignored)
  and is never logged, printed, or committed.

## Known limitations

- Both `*_CONTEXT_POOL`s in `ai/schemas.py` currently hold exactly **one** confirmed-valid
  combination each (Jakarta Selatan / Kebayoran Baru / Senayan). This means location and
  the other dropdown-constrained fields don't yet vary run-to-run - only the AI/Faker-driven
  free-text fields do. The pool is a list specifically so more confirmed-live combinations
  can be appended later without touching `ai/data_generator.py`; adding one requires
  actually walking the cascade live (web or `maestro hierarchy`) first, per this repo's
  "confirmed live, not guessed" standard - see README.
