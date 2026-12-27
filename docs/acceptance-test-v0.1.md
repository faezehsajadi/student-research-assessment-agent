# Synthetic cohort acceptance test — v0.1

**Tested baseline:** Git commit `1b13bbca6f85e46b0ae359c1d12232de9713b3f5`. The 35 implementation, rubric, test and existing example files were verified against the live GitHub tree before the acceptance run. The [GitHub Actions run](https://github.com/faezehsajadi/student-research-assessment-agent/actions/runs/52135136654) passed on Python 3.10 and 3.12 (19 unit tests, existing CLI case, mock-DOM JavaScript test).

## Experiment

13 fictional submissions, each evaluated against 11 pre-defined criteria. Twelve cases exercise the supported rules; the thirteenth is a negative control for a claim outside the currently implemented rule set. Expectations are defined in the harness *before* invoking the assessment CLI. The harness runs the published batch entry point, reads saved reports, compares every criterion status, revises three submissions, and runs a changed rubric. No real student records are used.

| Scenario | Deliberate condition | Observed behavior |
|---|---|---|
| S01 | Complete evidence; harmless code-execution sentinel | Checks confirmed; scientific judgement left to instructor; sentinel not executed |
| S02 | Claims 20 passing tests; saved logs show 18 | Passing-count inconsistency flagged |
| S03 | Reference export missing | Missing flagged |
| S04 | Logs from a different run | Both count checks flagged inconsistent |
| S05 | Duplicate observation ID | Both count checks require human review |
| S06 | Code file missing | Missing flagged |
| S07 | Malformed CSV | Count checks require human review |
| S08 | Topic differs from instructor-approved title | Inconsistent flagged |
| S09 | A passing-count claim is explicitly null/not measured | Missing flagged |
| S10 | Expected heading is absent in extracted text | Human review, not fabricated confirmation |
| S11 | Wrong total test-count claim | Inconsistent flagged |
| S12 | Empty paper | Missing file content and human review on heading |
| S13 | Paper states 20/20, but claims JSON and logs agree on 18/20 | **Narrative discrepancy not detected.** Structured comparison is confirmed within its limited scope only. |

## Results

All 143 configured criterion-status comparisons matched the expected labels in the first run; the same 143 matched after corrections. The first pass yielded 102 confirmed, 5 inconsistent, 4 missing and 32 human-review findings. There were zero false confirmations **relative to the configured mechanical checks**. This is not a general accuracy estimate: expected labels cover only the supported rules and explicitly include the negative-control limitation.

| Run | Criteria evaluated | Cached draft findings reused |
|---|---:|---:|
| First | 143 | 0 |
| Identical cohort | 0 | 143 |
| Three revised submissions | 14 | 129 |
| Changed instructor rubric | 143 | 0 |

The partial revision avoided 129/143 (90.2%) repeated criterion evaluations in this particular fixture. Elapsed instructor time, scientific review quality and generalization have not been measured. The intentionally unexecuted sentinel file did not create a marker in the Python run.

## Limitation requiring development

The agent currently compares **structured JSON claims to saved CSV**, not numbers automatically extracted from manuscript prose. S13 shows why this matters. A matching JSON/CSV pair must never be interpreted as manuscript-level agreement. A later extractor must bind the exact text/table claim to a criterion and source location, compare it against the same run, and label ambiguous or unparseable claims for human review. This is tracked in [issue #8](https://github.com/faezehsajadi/student-research-assessment-agent/issues/8).

The institutional Moodle connector, live model and isolated reproduction runner were not tested; none is deployed. The actual browser UI remains unverified in a real browser; mock-DOM checks passed. No student source code was executed.

## Reproduce

From repository root, use an empty output directory:

```bash
python tests/acceptance_cohort.py --output /tmp/assessment-acceptance
```

The [test harness](../tests/acceptance_cohort.py) generates synthetic data, invokes the entry point, asserts the expected scoped statuses and writes complete JSON results. The [saved result](../examples/acceptance-results.json) includes per-criterion expected/observed values for the initial and revised runs.
