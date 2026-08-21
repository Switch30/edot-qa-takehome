# AI Usage

Status: **skeleton — to be filled in as Phase 3A/3B are built.**

## Which model, and why

TODO once the AI client is implemented. Default provider is Anthropic (Claude); the client
is written against a pluggable interface so a different provider could be swapped in.

## Where AI runs

- **While writing the tests**: TODO — document which parts of the Playwright/Maestro code
  were AI-assisted vs. hand-written/reviewed, and how they were verified.
- **During the run (Phase 3A)**: a module generates realistic Indonesian business data
  (company + customer) before each relevant test, validated against a schema before use.
- **After the run (Phase 3B)**: a triage script reads the Allure results and, for each
  failure, proposes a verdict (script/environment defect, product bug, or flaky) with the
  evidence behind it.

## Exact prompts sent

TODO — record the literal prompt templates used by both Phase 3A and 3B here once written.

## What happens when the AI is unavailable or returns something invalid

- **3A (test data)**: if `AI_API_KEY` is unset, or the model's output fails schema
  validation after a retry, the module falls back to Faker-generated data automatically —
  the suite still runs fully offline and in CI. The data actually used (AI or Faker) is
  attached to the Allure report either way.
- **3B (triage)**: if `AI_API_KEY` is unset or the call fails, the script still runs the
  deterministic evidence-walk (exception vs. assertion, locator resolution, precondition
  order, expected-value correctness, reproducibility) and outputs a report with the evidence
  and verdict — it just skips the AI-written narration layer on top.

## What AI was deliberately not allowed to do, and why

- Never weakens, skips, or rewrites an assertion, never swallows a failure in try/except,
  never changes an expected value to match an actual result. A failing test stays failing —
  this is enforced by the triage script's design (read-only over Allure results, no ability
  to modify test files or expected values) as well as by review.
- The triage verdict is a proposal for a human — it does not auto-file bugs or auto-close
  anything.
- The API key is read from an environment variable only and is never committed (see
  `.env.example` / `.gitignore`).
