# Student Research Assessment Agent
**Architecture proposal v0.1 — for review before implementation**

## Purpose
A local-first, evidence-based assistant for instructors reviewing research projects. It compares submissions with an instructor-defined rubric; flags incomplete or inconsistent evidence; and prepares an auditable review. It does not decide grades autonomously.

## Inputs and outputs
| Input | Proposed format |
|---|---|
| Instructor's approved scope and rubric | JSON/YAML configuration; expected deliverables, criteria, weights |
| Paper and presentation | DOCX/PDF/PPTX via read-only adapters |
| Code and reproduction instructions | Repository snapshot or local folder (never execute automatically) |
| Test data and saved results | CSV/JSON, logs, manifest and optional commit ID |
| References | RIS/BibTeX export |

Outputs: a per-criterion review, evidence locations, discrepancies and missing items, suggestions for revision, and (only after instructor review) an optional grade export. Evidence without verification is labelled **missing**, **inconsistent** or **needs human review**, never treated as a measured result.

## Architecture
```mermaid
flowchart TD
    I[Instructor: topic, rubric, required artifacts] --> A[Intake and inventory]
    S[Submission: paper, slides, code, data, logs, references] --> A
    A --> P[Read-only extraction]
    P --> V[Deterministic validators]
    P --> L[Optional AI reviewer]
    I --> V
    I --> L
    V --> E[Evidence register]
    L --> E
    V -. only with approval .-> X[Isolated reproduction runner]
    X --> E
    E --> H{Instructor review and approval}
    H --> O[Review report and feedback]
    H --> G[Optional approved grade export]
```

1. **Intake:** creates a local inventory; checks required files, file types, versions, and safe paths.
2. **Extraction:** reads text, table cells, metadata and saved result records; attaches source locations.
3. **Validators:** compares numerical claims with evidence files and run parameters, checks rubric requirements and distinguishes absent tests from failed tests. Rules are deterministic and tested.
4. **AI reviewer (optional):** evaluates scope, logic, scientific method, clarity and limitations against the instructor's rubric. It must cite evidence; its output remains provisional. A local model is preferred for sensitive material. External model calls require authorization and a minimized/redacted data policy.
5. **Evidence register:** records criterion, finding, status, source, observed/claimed values, and proposed next step. Statuses: confirmed, inconsistent, missing, needs human review.
6. **Reproduction runner (later):** optionally runs authorized experiments in a separately isolated environment, with no secrets, restricted network access and resource limits. Never run untrusted code on the host by default.
7. **Human gate:** instructor reviews evidence and decides grades. Export only approved feedback/scores; no automatic LMS writes or emails.

## Proposed repository structure

```text
student-research-assessment-agent/
├── README.md
├── CONTRIBUTING.md
├── SECURITY.md
├── LICENSE                     # MIT license
├── pyproject.toml
├── src/
│   └── research_review/
│       ├── cli.py               # local command-line entry point
│       ├── intake.py            # safe file inventory
│       ├── rubric.py            # criteria/weights configuration
│       ├── extractors/          # document and structured-data adapters
│       ├── validators/          # deterministic checks
│       ├── evidence.py          # traceable findings and statuses
│       ├── review_agent.py      # optional AI reviewer interface
│       ├── reporting.py         # Markdown/JSON/CSV reports
│       └── approval.py          # instructor review / export boundary
├── rubrics/
│   └── generic_research_project.json
├── examples/
│   ├── synthetic_complete/
│   ├── synthetic_inconsistent/
│   └── sample_review.md
├── tests/
│   ├── test_intake.py
│   ├── test_validators.py
│   └── test_reporting.py
├── docs/
│   ├── architecture.md
│   ├── review_policy.md
│   └── roadmap.md
└── .github/
    ├── ISSUE_TEMPLATE/
    ├── pull_request_template.md
    └── workflows/tests.yml
```

## MVP and roadmap
| Version | A bounded, testable deliverable |
|---|---|
| v0.1 | Local CLI, configurable rubric, file inventory, CSV/JSON claim matching, human-review report; fictional fixtures; no cloud model |
| v0.2 | Read-only DOCX/PDF and bibliography adapters; source locations; model interface with structured evidence |
| v0.3 | Optional isolated experiment reproduction; comparison of report claims to saved results; automated tests |
| v0.4 | Instructor review interface, editable rubric and approved export; multilingual feedback |

## Example of the intended review (fictional)
| Criterion | Claim | Evidence | Status | Next step |
|---|---|---|---|---|
| Results | 20/20 tests passed | 18/20 passed in results.csv | Inconsistent | Correct claim or supply a verified run |
| References | Reference library delivered | No RIS/BibTeX file | Missing | Supply export |
| Scientific interpretation | Method supports conclusion | Requires instructor assessment | Human review | Review assumptions and limitations |

## Open-source collaboration
The public repository contains implementation, tests, generic rubrics, and synthetic examples only. Real student submissions, identities, private repositories, grades and university records remain local and are excluded from public commits.

Starter contributions:
- Improve safe input validation and add regression tests.
- Add a deterministic CSV/JSON metric validator.
- Add a document extractor with page/table location support.
- Improve the Markdown report renderer and accessible interface.
- Add independent synthetic evaluation cases.

Each issue should specify its expected behavior, acceptance criteria and a fictional fixture. Contributors fork, create a branch, run tests and submit a pull request; a maintainer reviews the changes before merging. Public releases are optional and have no student records.

**Decision before implementation:** confirm that the v0.1 scope is sufficient and choose whether the initial user interface should be CLI or a local browser dashboard.
