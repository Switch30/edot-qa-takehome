"""
Phase 3B - AI-assisted failure triage.

Reads every `*-result.json` in an Allure results directory (default `allure-results/`,
which this repo's `pytest.ini` writes to and does NOT clear between runs - so multiple
attempts of the same test can coexist there, and reproducibility across them is a real
signal, not just a single data point) and, for every failed/broken test, proposes a
verdict:

  - product_bug         - matches a documented, confirmed-live app defect (see README's
                           "Known issues"), or clearly the app's own response independent
                           of anything this suite controls.
  - environment_defect   - infra/tooling/device issue (Maestro install permission, no
                           device attached, ...), not a defect in the app OR the test code.
  - script_defect        - looks like a problem in the test/flow itself (stale/incorrect
                           locator) rather than the app or the environment.
  - unknown              - no fingerprint matched; needs a human look, optionally with an
                           AI-written narrative hypothesis attached.

The verdict is ALWAYS produced by the deterministic evidence-walk below, never by the AI -
see AI_USAGE.md "What AI was deliberately not allowed to do". When AI_API_KEY is
configured, the AI is asked only to WRITE UP a short narrative for a human reviewer on top
of the verdict/evidence already decided - that narrative is clearly labeled and never
treated as authoritative, and its absence (no key, or the call fails) never blocks the
report. This script is read-only: it never modifies test files, expected values, or Allure
results, and never files/closes anything - it only writes a report for a human to act on.

Usage: python -m ai.triage [--results-dir allure-results] [--out ai/triage_report.md]
"""
from __future__ import annotations

import argparse
import glob
import json
import os
from collections import defaultdict
from dataclasses import dataclass
from typing import Callable, Optional

from ai.client import get_client

DEFAULT_RESULTS_DIR = "allure-results"
DEFAULT_OUT = "ai/triage_report.md"


def _has(haystack: str, *needles: str) -> bool:
    haystack = haystack.lower()
    return all(n.lower() in haystack for n in needles)


@dataclass
class Fingerprint:
    match: Callable[[str, str], bool]
    verdict: str
    label: str
    reference: str


# Checked in order against `name` (test name) + `evidence` (message + trace + any text
# attachment content) - first match wins. Kept anchored to CONFIRMED findings in this
# repo's README, not speculation - an unmatched failure falls through to "unknown" rather
# than guess.
FINGERPRINTS: list[Fingerprint] = [
    Fingerprint(
        match=lambda name, text: "test_tc_web_002" in name and _has(text, "incorrect password"),
        verdict="product_bug",
        label="Wrong-password banner leaks an internal trace hash",
        reference="README 'Known issues' - the banner shows a 32-hex-char trace id after "
        "'Incorrect password', confirmed live 2026-08-22. This test is meant to stay red "
        "until the app stops showing it.",
    ),
    Fingerprint(
        match=lambda name, text: "test_tc_web_007" in name and _has(text, "not to be visible"),
        verdict="product_bug",
        label="Deleted company's card keeps rendering in the list",
        reference="README 'Known issues' - the DELETE succeeds server-side (the list's own "
        "GET response no longer contains the record) while the frontend keeps the stale "
        "card. This test is meant to stay red.",
    ),
    Fingerprint(
        # Playwright's own timeout message never contains "500" - it only sees the missing
        # "success" toast, not the network response body behind it (see
        # web/tests/test_add_company_user.py's Step 12) - so this also matches on that
        # specific symptom, not just the literal status code.
        match=lambda name, text: "test_tc_web_006" in name
        and (_has(text, "500") or _has(text, "get_by_text(\"success\"")),
        verdict="product_bug",
        label="Company User creation fails with HTTP 500",
        reference="README 'Known issues' - 'error in account center' from POST "
        "/api/v1/company/user, reconfirmed live 2026-08-22. Surfaces in Playwright only as "
        "a timeout waiting for the post-submit 'success' toast, since the assertion never "
        "sees the network response body.",
    ),
    Fingerprint(
        match=lambda name, text: _has(text, "install_failed_user_restricted"),
        verdict="environment_defect",
        label="MIUI blocked Maestro's on-device helper app install",
        reference="README 'Setup' - MIUI/Xiaomi devices need Developer Options -> "
        "'Install via USB' enabled, plus approving a per-run on-device dialog.",
    ),
    Fingerprint(
        match=lambda name, text: _has(text, "no devices") or _has(text, "device offline"),
        verdict="environment_defect",
        label="No Android device/emulator visible to Maestro",
        reference="README 'Setup' - connect a device/emulator visible to `adb devices` "
        "before running the mobile suite.",
    ),
    Fingerprint(
        match=lambda name, text: _has(text, "unknown property"),
        verdict="script_defect",
        label="Maestro flow uses a property the installed Maestro CLI doesn't recognize",
        reference="The flow YAML references a property (e.g. a `timeout:` on a step) that "
        "this machine's `maestro --version` rejects at parse time - a flow/tooling-version "
        "mismatch, not an app defect. Check the property against the installed Maestro's "
        "supported syntax and either remove it or pin/upgrade the CLI.",
    ),
    Fingerprint(
        match=lambda name, text: name.startswith("test_tc_mob") and _has(text, "maestro"),
        verdict="environment_defect",
        label="Maestro flow failed without a more specific fingerprint",
        reference="See the attached maestro-output-*.txt for the raw CLI output - most "
        "commonly a device/app-state issue (app not installed/logged out, stale UI state "
        "left over from a previous run). Re-run against a freshly reset device before "
        "treating this as a product bug.",
    ),
    Fingerprint(
        match=lambda name, text: _has(text, "timeouterror") or _has(text, "waiting for"),
        verdict="script_defect",
        label="Locator timed out waiting for an element",
        reference="Likely a stale/incorrect selector, or a real UI change - compare "
        "against the relevant web/pages/*.py locator and confirm live before assuming "
        "this is a product bug.",
    ),
]


def _classify(name: str, evidence_text: str) -> Optional[Fingerprint]:
    for fp in FINGERPRINTS:
        if fp.match(name, evidence_text):
            return fp
    return None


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
            )
        )
    return records


_AI_NARRATION_PROMPT = """\
You are writing a short, human-readable narrative for a QA triage report. A deterministic \
rule-based system has ALREADY decided the verdict below - do not change it, do not propose \
a different verdict, do not speculate beyond the evidence given. In 2-4 plain sentences, \
explain what the evidence shows and why it's consistent with this verdict. If the evidence \
is genuinely ambiguous, say so plainly instead of inventing certainty.

Test: {name}
Verdict (already decided - do not change it): {verdict}
Evidence:
{evidence}
"""


def _ai_narrate(full_name: str, verdict: str, evidence: str) -> Optional[str]:
    try:
        client = get_client()
    except Exception:
        return None
    if client is None:
        return None
    try:
        return client.complete(
            _AI_NARRATION_PROMPT.format(name=full_name, verdict=verdict, evidence=evidence)
        ).strip()
    except Exception as exc:
        return f"(AI narration unavailable: {exc})"


def _reproducibility(group: list[ResultRecord]) -> str:
    if len(group) == 1:
        return "single run — reproducibility not yet established"
    statuses = {r.status for r in group}
    if len(statuses) == 1:
        return f"reproducible — failed identically in all {len(group)} recorded attempts"
    return (
        f"inconsistent across {len(group)} recorded attempts "
        f"({', '.join(sorted(statuses))}) — looks flaky, needs a closer look"
    )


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
        evidence_text = "\n".join([latest.message, latest.trace, latest.attachment_text])

        fp = _classify(latest.name, evidence_text)
        verdict = fp.verdict if fp else "unknown"
        label = fp.label if fp else "No matching fingerprint"
        reference = fp.reference if fp else "Needs manual review — see evidence below."

        evidence_snippet = (latest.message or latest.trace or "(no message/trace)").strip()
        if len(evidence_snippet) > 1200:
            evidence_snippet = evidence_snippet[:1200] + "\n... (truncated)"

        lines.append(f"## {latest.full_name}")
        lines.append("")
        lines.append(f"- **Verdict**: `{verdict}` — {label}")
        lines.append(f"- **Reference**: {reference}")
        lines.append(f"- **Reproducibility**: {_reproducibility(group)}")
        lines.append("- **Evidence**:")
        lines.append("  ```")
        for line in evidence_snippet.splitlines():
            lines.append(f"  {line}")
        lines.append("  ```")

        narration = _ai_narrate(latest.full_name, verdict, evidence_snippet)
        if narration:
            lines.append("")
            lines.append(f"- **AI-written narrative (non-authoritative)**: {narration}")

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
