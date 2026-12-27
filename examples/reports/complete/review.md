# Student Research Assessment Agent — draft review

Rubric: Generic research project — synthetic demonstration (1.0)

**Not a final grade.** Confirmed means the configured check passed on supplied evidence only.

| Criterion | Status | Detail | Evidence | Suggested / max | Next step |
|---|---|---|---|---|---|
| Approved project title | Confirmed | Values agree. | submission.json:title; instructor rubric:scope | 5 / 5 | Review underlying evidence. |
| Paper delivered | Confirmed | Required file is present (666 bytes). Contents not validated. | paper.md | 5 / 5 | Review contents separately. |
| Methods heading present | Confirmed | Expected heading text found. Layout, quality and order are not verified. | paper.md:line 6 | 5 / 5 | Review template styling and content manually. |
| Presentation delivered | Confirmed | Required file is present (260 bytes). Contents not validated. | slides.md | 5 / 5 | Review contents separately. |
| Source code delivered | Confirmed | Required file is present (311 bytes). Contents not validated. | experiment.py | 5 / 5 | Review contents separately. |
| Reported run matches manifest | Confirmed | Values agree. | submission.json:run_id; claims.json:run_id | 5 / 5 | Review underlying evidence. |
| Number of test cases | Confirmed | Reported count: 20; saved evidence count: 20. Counts do not prove the experiment was executed correctly. | claims.json:tested; results.csv:20 data rows | 10 / 10 | Review experimental validity. |
| Count of passing test cases | Confirmed | Reported count: 18; saved evidence count: 18. Counts do not prove the experiment was executed correctly. | claims.json:passed; results.csv:20 data rows | 10 / 10 | Review experimental validity. |
| Reference export supplied | Confirmed | Required file is present (196 bytes). Contents not validated. | references.bib | 5 / 5 | Review contents separately. |
| Scientific validity of the method | Human review | Scientific judgement is required. No automatic conclusion or grade. | None | Manual / 25 | Review the method and conclusions against the rubric. |
| Interpretation and limitations | Human review | Scientific judgement is required. No automatic conclusion or grade. | None | Manual / 20 | Review the method and conclusions against the rubric. |

## Decision boundary

Mechanical suggestions: 55 / 55 available automated points.
No final grade is calculated. The instructor must review every criterion. No student code was executed.
