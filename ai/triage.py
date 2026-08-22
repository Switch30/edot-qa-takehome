"""
Phase 3B - AI-assisted failure triage.

Reads every `*-result.json` in an Allure results directory (default `allure-results/`,
which this repo's `pytest.ini` writes to and does NOT clear between runs - so multiple
attempts of the same test can coexist there, and reproducibility across them is a real
signal) and, for every failed/broken test, walks the evidence in the order the brief
specifies and stops at the first match:

  1. Exception (element not found, timeout) or a clean failed assertion? An exception is
     almost always script/environment, not a bug.
  2. Did the locator resolve to the intended, UNIQUE element?
  3. Did every step before the assertion succeed, and were preconditions met?
  4. Was the expected value itself correct, i.e. is the mismatch a genuine product
     behavior difference rather than a bad expectation in the test?
  5. Does it reproduce consistently, or only sometimes? Intermittent means flaky.

Verdict is always one of exactly three values: "script/environment defect", "product bug",
or "flaky" - matching the brief's spec (a rare fourth outcome, "needs review", is used only
when step 4 can't be resolved deterministically AND no AI is available to help judge it;
see `_ai_judge` below).

Steps 1-3 are pure evidence-walk logic - they generalize to ANY failure, including one a
reviewer introduces later (e.g. "point a locator at the wrong element"), not just the bugs
already known to this codebase. `KNOWN_FINDINGS` is a SEPARATE, earlier-checked table of
this project's own previously-investigated defects, used only when we have INDEPENDENT
confirmation beyond what Allure's evidence alone shows (e.g. TC-WEB-006's failure looks
exactly like a step-1 "element not found" timeout, but network capture during
investigation showed it's actually masking a real HTTP 500 - see README "Known issues").
Everything not in that table goes through the plain generic walk, unmodified.

Step 4, when the generic walk reaches it, is genuinely ambiguous from evidence alone for a
failure this codebase has never seen before - that's the one place an AI call is used to
help PROPOSE the verdict (not just narrate one already decided), same as any human triager
would use judgement here. AI is never involved in steps 1-3: those are decided by evidence
that's mechanically checkable, so there's nothing to be "unavailable" - only step 4 has a
graceful "needs review" fallback when there's no API key.

This script is read-only: it never modifies test files, expected values, or Allure results,
and never files/closes anything - it only writes a report for a human to act on.

Usage: python -m ai.triage [--results-dir allure-results] [--out ai/triage_report.md]
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import re
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Callable, Literal, Optional

from pydantic import BaseModel, ValidationError

from ai.client import get_client

DEFAULT_RESULTS_DIR = "allure-results"
DEFAULT_OUT = "ai/triage_report.md"

VERDICT_SCRIPT_ENV = "script/environment defect"
VERDICT_PRODUCT_BUG = "product bug"
VERDICT_FLAKY = "flaky"
VERDICT_NEEDS_REVIEW = "needs review"


def _has(haystack: str, *needles: str) -> bool:
    haystack = haystack.lower()
    return all(n.lower() in haystack for n in needles)


# --- Data model --------------------------------------------------------------------------


@dataclass
class ResultRecord:
    name: str
    full_name: str
    status: str
    message: str
    trace: str
    start: int
    history_id: str
    attachment_text: str
    steps: list[dict] = field(default_factory=list)

    @property
    def platform(self) -> str:
        return "mobile" if self.name.startswith("test_tc_mob") else "web"

    @property
    def evidence_text(self) -> str:
        return "\n".join([self.message, self.trace, self.attachment_text])

    @property
    def concise_evidence(self) -> str:
        """Message + attachment text only - NOT `trace`. Playwright's own concise failure
        summary (including its full call log) lives entirely in `message`; `trace` is
        pytest's Python-level traceback, which quotes surrounding TEST SOURCE CODE - a
        recipe for false-positive substring matches (e.g. a docstring or an unrelated
        `expect(...)` call elsewhere in the same test function mentioning a keyword we're
        pattern-matching for). KNOWN_FINDINGS and gates 1-2 use this narrower, more
        reliable scope; only the AI judgement in gate 4 gets the wider `evidence_text`."""
        return "\n".join([self.message, self.attachment_text])


def _read_attachment_text(results_dir: str, attachments: list[dict]) -> str:
    chunks = []
    for att in attachments:
        if not str(att.get("type", "")).startswith("text/"):
            continue
        path = os.path.join(results_dir, att.get("source", ""))
        try:
            with open(path, errors="replace") as f:
                chunks.append(f.read())
        except OSError:
            continue
    return "\n".join(chunks)


def _load_results(results_dir: str) -> list[ResultRecord]:
    records = []
    for path in sorted(glob.glob(os.path.join(results_dir, "*-result.json"))):
        with open(path) as f:
            d = json.load(f)
        status = d.get("status")
        if status not in ("failed", "broken"):
            continue
        details = d.get("statusDetails") or {}
        records.append(
            ResultRecord(
                name=d.get("name", ""),
                full_name=d.get("fullName", d.get("name", "")),
                status=status,
                message=details.get("message") or "",
                trace=details.get("trace") or "",
                start=d.get("start", 0),
                history_id=d.get("historyId") or d.get("fullName") or d.get("name", ""),
                attachment_text=_read_attachment_text(results_dir, d.get("attachments") or []),
                steps=d.get("steps") or [],
            )
        )
    return records


# --- Known, independently-confirmed findings (checked BEFORE the generic walk) -----------


@dataclass
class KnownFinding:
    match: Callable[[str, str], bool]
    label: str
    reference: str


KNOWN_FINDINGS: list[KnownFinding] = [
    KnownFinding(
        match=lambda name, text: "test_tc_web_002" in name and _has(text, "incorrect password"),
        label="Wrong-password banner leaks an internal trace hash",
        reference="README 'Known issues' - the banner shows a 32-hex-char trace id after "
        "'Incorrect password', confirmed live by reading the real DOM. This test is meant "
        "to stay red until the app stops showing it.",
    ),
    KnownFinding(
        match=lambda name, text: "test_tc_web_007" in name and _has(text, "not to be visible"),
        label="Deleted company's card keeps rendering in the list",
        reference="README 'Known issues' - independently confirmed via network capture: on "
        "the same page load where the stale card is still visible, the raw GET "
        "/api/v1/company response the page itself fetched no longer contains the deleted "
        "record. Looks like a plain assertion mismatch, but it's a frontend rendering bug.",
    ),
    KnownFinding(
        match=lambda name, text: "test_tc_web_006" in name and _has(text, "get_by_text(\"success\""),
        label="Company User creation fails with HTTP 500",
        reference="README 'Known issues' - independently confirmed via the network response "
        "('error in account center' from POST /api/v1/company/user). Surfaces in Playwright "
        "only as a timeout waiting for the post-submit 'success' toast (looks like Gate 1's "
        "generic 'element not found' pattern), since the assertion never sees the response "
        "body - promoted to product bug here specifically because of that independent "
        "network confirmation, not because a timeout is normally trusted as a real bug. Note "
        "this only matches THIS specific symptom (the missing success toast on Step 12) - a "
        "different failure elsewhere in the same test (e.g. an earlier field not holding "
        "its value) correctly falls through to the generic walk instead, since it may be an "
        "unrelated, not-yet-investigated issue.",
    ),
]


def _match_known_finding(record: ResultRecord) -> Optional[KnownFinding]:
    for kf in KNOWN_FINDINGS:
        if kf.match(record.name, record.concise_evidence):
            return kf
    return None


# --- Generic evidence-walk (applies to ANY failure, known or not) ------------------------

_MOBILE_INFRA_PATTERNS = [
    ("install_failed_user_restricted", "MIUI blocked Maestro's on-device helper app install - "
     "see README 'Setup' (Developer Options -> 'Install via USB')."),
    ("unknown property", "the flow YAML uses a property the installed Maestro CLI doesn't "
     "recognize - a flow/tooling-version mismatch, not an app defect."),
    ("no devices", "no Android device/emulator visible to Maestro."),
    ("device offline", "the Android device/emulator was offline."),
]


def _gate_exception(record: ResultRecord) -> Optional[str]:
    """Gate 1: exception vs a clean, resolved assertion mismatch."""
    if record.status == "broken":
        return "the test raised an unhandled exception (Allure status=broken) rather than a clean assertion failure"

    text = record.concise_evidence
    if record.platform == "mobile":
        for pattern, reason in _MOBILE_INFRA_PATTERNS:
            if pattern in text.lower():
                return reason

    if "<element(s) not found>" in text:
        return "the locator never resolved to any element (not-found/timeout), not a value mismatch"
    if "waiting for" in text.lower() and "locator resolved to" not in text.lower():
        return "timed out waiting for the element - it never resolved, so there's no actual value to compare"
    return None


def _gate_ambiguous_locator(record: ResultRecord) -> Optional[str]:
    """Gate 2: did the locator resolve to a single, intended element?"""
    text = record.concise_evidence
    if "strict mode violation" in text.lower():
        return "the locator matched more than one element (Playwright strict-mode violation) - not unique"
    return None


def _gate_precondition(record: ResultRecord) -> Optional[str]:
    """Gate 3: did every step before the assertion succeed / were preconditions met?"""
    failing_steps = [s for s in record.steps if s.get("status") not in (None, "passed")]
    if failing_steps and "precondition" in failing_steps[0].get("name", "").lower():
        return f"the failing step itself is a precondition/setup step ({failing_steps[0]['name']!r}), not the behavior under test"
    return None


class _Judgement(BaseModel):
    verdict: Literal["product bug", "script/environment defect"]
    reasoning: str


_JUDGEMENT_PROMPT = """\
You are helping triage a failing automated test. Deterministic checks already ruled out: a \
raw exception/timeout, a non-unique/ambiguous locator, and a failed precondition step - \
none of those apply here, so the locator resolved to a real element and the assertion \
compared a real, observed value against the test's expected value, and they differ.

Decide: is this most likely a PRODUCT BUG (the app's real behavior differs from what a \
reasonable test would expect) or a SCRIPT/ENVIRONMENT DEFECT (the test's own expected \
value looks wrong, stale, or environment-specific)? Do not guess wildly - if the evidence \
genuinely doesn't distinguish the two, say so in your reasoning and pick the more likely \
option, briefly explaining the uncertainty.

Test: {name}
Evidence:
{evidence}

Respond with ONLY a JSON object, no prose, no markdown fences:
{{"verdict": "product bug" or "script/environment defect", "reasoning": "<1-2 sentences>"}}
"""


def _ai_judge(record: ResultRecord) -> Optional[_Judgement]:
    try:
        client = get_client()
    except Exception:
        return None
    if client is None:
        return None

    evidence = record.evidence_text.strip()
    if len(evidence) > 1500:
        evidence = evidence[:1500] + "\n... (truncated)"
    prompt = _JUDGEMENT_PROMPT.format(name=record.full_name, evidence=evidence)

    for attempt in range(2):
        try:
            raw = client.complete(prompt).strip()
            raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw, flags=re.MULTILINE).strip()
            return _Judgement.model_validate(json.loads(raw))
        except (json.JSONDecodeError, ValidationError) as exc:
            prompt = (
                f"{prompt}\n\nYour previous response failed validation: {exc}\n"
                "Return a corrected JSON object only."
            )
        except Exception:
            return None
    return None


def _reproducibility(group: list[ResultRecord]) -> tuple[str, bool]:
    """Returns (description, inconsistent). `inconsistent` is True only when we've SEEN
    both a pass-like and fail-like outcome across recorded attempts - the brief's own
    wording ('does it reproduce consistently, or only sometimes') requires having actually
    observed both, not just a single unconfirmed data point."""
    if len(group) == 1:
        return "single run — reproducibility not yet established", False
    statuses = {r.status for r in group}
    if len(statuses) == 1:
        return f"reproducible — failed identically in all {len(group)} recorded attempts", False
    return (
        f"inconsistent across {len(group)} recorded attempts "
        f"({', '.join(sorted(statuses))}) — intermittent, looks flaky",
        True,
    )


def triage_one(record: ResultRecord, group: list[ResultRecord]) -> dict:
    repro_desc, repro_inconsistent = _reproducibility(group)

    kf = _match_known_finding(record)
    if kf is not None:
        verdict = VERDICT_FLAKY if repro_inconsistent else VERDICT_PRODUCT_BUG
        return {
            "verdict": verdict,
            "reason": f"known, independently-confirmed finding: {kf.label}",
            "reference": kf.reference,
            "reproducibility": repro_desc,
            "ai_used": False,
        }

    for gate_name, gate in (
        ("exception", _gate_exception),
        ("locator uniqueness", _gate_ambiguous_locator),
        ("precondition", _gate_precondition),
    ):
        reason = gate(record)
        if reason:
            return {
                "verdict": VERDICT_SCRIPT_ENV,
                "reason": f"[{gate_name}] {reason}",
                "reference": "generic evidence-walk (no product-specific finding needed)",
                "reproducibility": repro_desc,
                "ai_used": False,
            }

    judgement = _ai_judge(record)
    if judgement is None:
        return {
            "verdict": VERDICT_NEEDS_REVIEW,
            "reason": "passed the exception/locator/precondition gates (a real, resolved "
            "assertion mismatch), but no AI is configured to judge whether the expected "
            "value itself is correct - needs a human look",
            "reference": "set AI_API_KEY to let this be judged automatically",
            "reproducibility": repro_desc,
            "ai_used": False,
        }

    verdict = judgement.verdict
    if verdict == VERDICT_PRODUCT_BUG and repro_inconsistent:
        verdict = VERDICT_FLAKY
    return {
        "verdict": verdict,
        "reason": judgement.reasoning,
        "reference": "AI-assisted judgement (Gemini) over evidence that passed all deterministic gates",
        "reproducibility": repro_desc,
        "ai_used": True,
    }


def run_triage(results_dir: str = DEFAULT_RESULTS_DIR) -> str:
    records = _load_results(results_dir)
    if not records:
        return f"# Triage report\n\nNo failed/broken results found in `{results_dir}`.\n"

    by_history: dict[str, list[ResultRecord]] = defaultdict(list)
    for r in records:
        by_history[r.history_id].append(r)

    lines = [
        "# Triage report",
        "",
        f"Source: `{results_dir}` ({len(records)} failed/broken result(s), "
        f"{len(by_history)} distinct test(s))",
        "",
    ]

    for _, group in sorted(by_history.items(), key=lambda kv: kv[1][0].full_name):
        group = sorted(group, key=lambda r: r.start)
        latest = group[-1]
        result = triage_one(latest, group)

        evidence_snippet = (latest.message or latest.trace or "(no message/trace)").strip()
        if len(evidence_snippet) > 1200:
            evidence_snippet = evidence_snippet[:1200] + "\n... (truncated)"

        lines.append(f"## {latest.full_name}")
        lines.append("")
        lines.append(f"- **Verdict**: `{result['verdict']}`")
        lines.append(f"- **Reason**: {result['reason']}")
        lines.append(f"- **Reference**: {result['reference']}")
        lines.append(f"- **Reproducibility**: {result['reproducibility']}")
        lines.append(
            f"- **AI used for verdict**: {'yes (step 4 judgement)' if result['ai_used'] else 'no (deterministic gate or known finding)'}"
        )
        lines.append("- **Evidence**:")
        lines.append("  ```")
        for line in evidence_snippet.splitlines():
            lines.append(f"  {line}")
        lines.append("  ```")
        lines.append("")

    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Phase 3B - AI-assisted failure triage")
    parser.add_argument("--results-dir", default=DEFAULT_RESULTS_DIR)
    parser.add_argument("--out", default=DEFAULT_OUT)
    args = parser.parse_args()

    report = run_triage(args.results_dir)
    out_dir = os.path.dirname(args.out)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    with open(args.out, "w") as f:
        f.write(report)
    print(report)
    print(f"\nWritten to {args.out}")


if __name__ == "__main__":
    main()
