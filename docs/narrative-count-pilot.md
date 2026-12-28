# Narrative claim extraction and count verification (development pilot)

**Architecture:** M04/M05; FR-04/FR-05. **Tracking:** [Issue #8](https://github.com/faezehsajadi/student-research-assessment-agent/issues/8).
This is a first, intentionally restricted vertical slice toward v0.2, not a new released product. The v0.1.0 rubric, public demo and tag remain unchanged.

## What is implemented

The opt-in criterion `narrative_count` extracts one explicit English test-case pass count with a run identifier from a Results section in Markdown or a DOCX body paragraph under a built-in Heading style. It stores the exact source sentence, document digest, source locator and character offsets, then requires a unique common run across the manuscript, submission manifest, structured JSON and every saved observation. It compares the reported numerator **and** denominator with the structured claim and independently counts the saved CSV rows.

Supported forms include:

- `18 of 20 test cases passed in synthetic-run-01.`
- `18/20 test cases passed in synthetic-run-01.`
- `18 out of 20 test cases passed in synthetic-run-01.`

These must be direct positive statements, not target/conditional claims or quoted/code examples. Markdown uses an explicit Results heading; DOCX uses a built-in Heading style and direct body paragraphs. Statements in tables or images, PDF extraction, other metrics, different languages, nuanced context and free-form scientific interpretation are out of scope for this first adapter. A report with multiple candidate claims, ambiguous or unsupported prose or incompatible run IDs receives `human_review`. Missing inputs or undeclared measured counts are `missing`. Count conflicts after valid run binding are `inconsistent`. Matching counts are scoped `confirmed`, not a judgement about scientific validity, aggregation definitions, evidence authenticity, or execution.

### Evidence contracts

The JSON report includes additive `provenance` for this check only, with schema `narrative-count-1`:

- `claims[]`: claim ID, metric, numerator, denominator, unit, run identifier and source span (artifact, SHA-256, exact excerpt, line/body-paragraph and character offsets).
- `binding`: run, linked manifest/claims/results digests and source locators, if verification can bind one run.
- `counts`: manuscript, structured JSON and observed saved-row counts, only for a supported, comparable result.

The HTML and Markdown reports expose the exact source sentence. The pilot finding is advisory, zero points; it cannot change the 100-point example rubric or assign automatic marks. An instructor's final judgement remains mandatory. The batch cache includes the manuscript and manifest dependencies; an edited manuscript invalidates the narrative finding rather than reusing a stale confirmation. Untrusted input is read-only; no LLM, tool execution, code execution, external data or real student materials are used.

### Required evidence

`submission.json` must declare `run_id`. `claims.json` must hold the same run ID, nonnegative integer `passed` and positive integer `tested` with `passed <= tested`. `results.csv` requires unique nonblank canonical `case_id`, identical `run_id` and `passed` values exactly `true` or `false`. Duplicate/malformed rows, unsupported types and duplicate JSON keys are not silently accepted. This adapter binds run IDs, not a verified code commit or dataset version; establish those through separately documented provenance. File hashes identify reviewed bytes but do not demonstrate authorship or truthful data.

## Decisive regression: S13

The original v0.1.0 structured check does not detect a manuscript contradiction when JSON and CSV agree. This pilot's synthetic source shows:

| Artifact | Reported or computed result |
|---|---:|
| `paper.md:line 12` (explicit prose sentence) | 20/20 |
| `claims.json` (structured claim) | 18/20 |
| `results.csv` (independent saved-row count) | 18/20 |

**New scoped narrative finding: inconsistent.** The original structured rule remains confirmed, because that rule checks JSON versus CSV only. The report keeps both findings visible and explains their distinct scopes.

- [Synthetic S13 source bundle](../examples/narrative_s13/)
- [Rendered Markdown review](../examples/reports/narrative_s13/review.md)
- [Machine-readable evidence report](../examples/reports/narrative_s13/review.json)

Reproduce from the repository root (use an output folder outside the submission):

```bash
python -m research_review --submission examples/narrative_s13 --rubric rubrics/narrative_count_pilot.json --output /tmp/narrative-s13
```

Open `/tmp/narrative-s13/review.html`, filter Inconsistent, expand Evidence and inspect the exact source sentence. The original rubric is preserved for baseline comparison.

## Fixed synthetic acceptance (28 December 2026)

| Measure | Observed |
|---|---:|
| Python unit/regression tests | 30/30 passed (20 baseline + 10 additional) |
| Original scoped cohort | 143/143 configured comparisons matched |
| New CLI scenarios | 25/25 status matches |
| Labelled supported claim spans | 18 |
| Extracted supported claim spans matched to annotations | 18/18 |
| Confirmed findings | 5 |
| False confirmations in those fixtures | 0/5 |
| Negative-control S13 | Inconsistency detected |
| Mock-DOM dashboard workflow | Passed |
| Real-browser automation for new report | Not run (Chromium executable unavailable in test environment) |

The new fixed synthetic suite independently prelabels claims and statuses, checks exact quote and hash provenance, and compares the resulting JSON from the same CLI used by the instructor. It includes direct/slash/out-of counts, wrong-run and mixed-run evidence, duplicate CSV/JSON, missing/not-measured counts, a changed denominator, hypothetical/negated/quoted/code examples, no Results heading, unsupported F1 and a DOCX Results paragraph. It also includes a multiple-claim abstention. The observed fixture precision and recall (18/18 for both) are **not** real-world generalization or a claim of exhaustive extraction. These rule-conforming examples exercise the implementation's stated boundary. Model precision, model recall, real instructor time, scientific assessment quality, table parsing and actual student evaluation are not measured.

Saved outputs: [summary](../examples/narrative-acceptance-summary.json) and [case-level results](../examples/narrative-acceptance-cases.json).

```bash
python -m unittest discover -s tests -v
node tests/dashboard_logic.js
python tests/acceptance_cohort.py --output /tmp/baseline-acceptance
python tests/narrative_acceptance.py --output /tmp/narrative-acceptance
```

Choose fresh output directories. Existing release fixtures and tests remain unchanged; the new acceptance suite is additional. This report does not establish broad language-model claim extraction.

## Next engineering slice (not implemented)

1. Add exact table/cell source anchors and a typed claim schema for supported new metrics.
2. Define an independent held-out labelled evaluation corpus including adversarial and semantically ambiguous claims.
3. Evaluate optional offline language-model extraction behind the identical claim interface; reject unsupported annotations and measure coverage, precision and recall.
4. Add explicit metric definitions, dataset/commit traceability, and deterministic recomputation plug-ins. Do not execute submitted code without an approved isolated worker.

The issue remains open for the larger table/claim-to-evidence milestone.
