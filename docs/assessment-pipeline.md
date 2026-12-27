# Assessment Pipeline

**Visual guide to the public v0.1 acceptance test.** This is a snapshot of an actual deterministic test with fictional submissions, not a live grading dashboard. The private instructor dashboard stays local and is separate from the public development board.

![Four-stage assessment infographic](assessment-pipeline.svg)

## Follow the evidence

| Stage | What to open | Status of public test |
|---|---|---|
| 01 Inputs | [Demo card #14](https://github.com/faezehsajadi/student-research-assessment-agent/issues/14) · [sample submission](../examples/complete) · [rubric](../rubrics/generic_research_project.json) | Fixtures generated |
| 02 Processing | [Demo card #15](https://github.com/faezehsajadi/student-research-assessment-agent/issues/15) · [acceptance harness](../tests/acceptance_cohort.py) | 143 configured checks executed |
| 03 Human review | [Example review](../examples/reports/inconsistent/review.md) · [reviewer dashboard source](../examples/reports/inconsistent/review.html) | 32 findings require human judgement; no grade assigned |
| 04 Results | [Demo card #16](https://github.com/faezehsajadi/student-research-assessment-agent/issues/16) · [saved per-criterion outcomes](../examples/acceptance-results.json) · [acceptance report](acceptance-test-v0.1.md) | Expected statuses matched 143/143 |

### Open the four-case walkthrough

| Case | Input | Observed result |
|---|---|---|
| S01 | Complete synthetic submission | 9 confirmed; 2 human review |
| S02 | Claim says 20 passed, saved output says 18 | 8 confirmed; 1 inconsistent; 2 human review |
| S03 | Reference export absent | 8 confirmed; 1 missing; 2 human review |
| S04 | Saved results have wrong run identifier | 7 confirmed; 2 inconsistent; 2 human review |

The full test contains 13 cases, not only these four. In the revised fixture, S02's passing count was corrected to 18, S03's references were restored, and S04's run ID was aligned. The batch reran 14 checks and reused 129 (90.2%). This is a test of the configured mechanical checks, not a general accuracy estimate, a measured reduction in grading time or a validation of scientific conclusions.

### Run the actual assessment UI locally

```bash
python -m research_review.batch --manifest examples/cohort.json --rubric rubrics/generic_research_project.json --output reports/cohort
```

Open `reports/cohort/index.html` in a browser. Click a submission to inspect the draft evidence report, manually review findings and approve any export. The local report is an operational prototype; the public infographic and GitHub Projects board are documentation and development tracking. Moodle, live AI advice and isolated reproduction are not deployed. Never publish private student work, scores or review reports.

[Open the GitHub Projects board](https://github.com/users/faezehsajadi/projects/2/views/1)
