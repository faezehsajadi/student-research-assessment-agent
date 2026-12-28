# Student Research Assessment Agent — draft review

Rubric: Narrative count pilot — synthetic demonstration (0.2-pilot-1)

**Not a final grade.** Confirmed means the configured check passed on supplied evidence only.

| Criterion | Status | Detail | Evidence | Suggested / max | Next step |
|---|---|---|---|---|---|
| Approved project title | Confirmed | Values agree. | submission.json:title; instructor rubric:scope | 5 / 5 | Review underlying evidence. |
| Paper delivered | Confirmed | Required file is present (666 bytes). Contents not validated. | paper.md | 5 / 5 | Review contents separately. |
| Methods heading present | Confirmed | Expected section label found as an exact extracted line. Heading style, layout, quality and order are not verified. | paper.md:line 6 | 5 / 5 | Review template styling and content manually. |
| Presentation delivered | Confirmed | Required file is present (260 bytes). Contents not validated. | slides.md | 5 / 5 | Review contents separately. |
| Source code delivered | Confirmed | Required file is present (311 bytes). Contents not validated. | experiment.py | 5 / 5 | Review contents separately. |
| Reported run matches manifest | Confirmed | Values agree. | submission.json:run_id; claims.json:run_id | 5 / 5 | Review underlying evidence. |
| Number of test cases | Confirmed | Reported count: 20; saved evidence count: 20. Counts do not prove the experiment was executed correctly. | claims.json:tested; results.csv:20 data rows | 10 / 10 | Review experimental validity. |
| Count of passing test cases | Confirmed | Reported count: 18; saved evidence count: 18. Counts do not prove the experiment was executed correctly. | claims.json:passed; results.csv:20 data rows | 10 / 10 | Review experimental validity. |
| Reference export supplied | Confirmed | Required file is present (196 bytes). Contents not validated. | references.bib | 5 / 5 | Review contents separately. |
| Scientific validity of the method | Human review | Scientific judgement is required. No automatic conclusion or grade. | None | Manual / 25 | Review the method and conclusions against the rubric. |
| Interpretation and limitations | Human review | Scientific judgement is required. No automatic conclusion or grade. | None | Manual / 20 | Review the method and conclusions against the rubric. |
| Manuscript / JSON / saved run count agreement | Inconsistent | Manuscript: 20/20; structured JSON: 18/20; saved CSV: 18/20. Run: synthetic-run-01. Scoped count comparison only; not scientific validity or log authenticity. | paper.md:line 12; submission.json:run_id; claims.json:tested,passed,run_id; results.csv:20 data rows; case_id,run_id,passed; Exact claim (paper.md:line 12): "20 of 20 test cases passed in synthetic-run-01." | Manual / 0 | Correct the conflicting count or provide matching evidence; instructor decides. |

## Decision boundary

Mechanical suggestions: 55 / 55 available automated points.
No final grade is calculated. The instructor must review every criterion. No student code was executed.
