# Software Architecture Document (SAD)
**Project:** Student Research Assessment Agent  
**Document version:** 1.0 · **Date:** 28 December 2026  
**Status:** Target architecture / approved design direction; implementation remains incremental  
**Baseline:** [v0.1.0 public pre-release](https://github.com/faezehsajadi/student-research-assessment-agent/releases/tag/v0.1.0), commit `27afd5b3e59556293a2963f2365bd49c305f0b98`  
**Maintainer:** Faezeh Sadat Sajadi

> The system assists research assessment. It does not independently certify scientific truth, determine a student's final grade, or execute submitted code by default. No real student materials are included in the public project.

## 1. Purpose and scope

Research instructors repeatedly check submissions against approved topics, required formats, rubrics, reported results and supporting artifacts. The target system reduces redundant review, prioritizes exceptions, and makes findings traceable to evidence. It must distinguish a missing artifact from contradictory evidence, uncertain interpretation and a mechanically confirmed check. Its contribution is evidence-based assessment assistance, not automatic academic judgement.

| Stakeholder | Need | Authority |
|---|---|---|
| Instructor | Configure criteria once; examine evidence, revisions and exceptions; approve feedback and grades | Owns rubric and final decisions |
| Student | Submit a versioned bundle, see private feedback, correct specific findings | May access only own authorized submission and feedback |
| Administrator | Operate a private installation, manage access and retention | System administration, not independent marking |
| Open-source contributor | Improve parsers, validators, accessibility and tests on synthetic data | Public source and fictional fixtures only |

**In scope:** research paper, presentation, code reference/archive, dataset or availability declaration, saved results, reference export; configurable rubrics; claim-level evidence; local assessment; human approval; version comparison; private feedback; grade export.

**Out of scope:** plagiarism or authorship detection, unqualified claims of reproducibility or model accuracy, compulsory cloud AI, automatic grade publication, live student data in public repositories, unsupported types of experiments, and unsolicited execution of student code. A course's own assessment policy remains authoritative.

## 2. System context and product architecture

![Target product architecture, horizontal view](product-architecture.svg)

The existing [engine diagram](architecture.svg) remains the description of the implemented prototype. The target architecture above adds the application and operations surrounding that engine. Public GitHub supports source development and issue tracking; a private local or institutional deployment handles submissions.

**Three assessment stages:** (A) Compliance answers whether the submitted materials meet defined requirements; (B) Evidence Verification tests whether a specific claim is supported by the matched artifact and run; (C) Scientific Evaluation drafts questions about methodological validity, conclusions and limitations for expert review. A confirmed result at A or B must not be promoted to scientific validity at C.

### Deployment decision

Start with a **local-first modular monolith** in Python: typed internal interfaces, a separate UI layer and independently testable services. Avoid a microservice fleet, hosted database or model API while establishing the core contracts. The same engine can run via the existing CLI or a future local web panel. A dedicated isolated worker is a separate trust boundary for optional code reproduction. A multi-user service comes later, after role access, audit and retention controls are verified. No institutional integration is assumed to exist.

## 3. Module inventory and baseline coverage

The classification below refers to the intended capabilities of each module: **Implemented** means the specified narrow local baseline works; **Partial** means some functionality exists but the target contract is incomplete; **Planned** means no working module is established. It does not assert production-readiness.

| ID | Module and target responsibility | v0.1.0 state | Next boundary / acceptance evidence |
|---|---|---|---|
| M01 | Rubric contract and deterministic rule configuration | Implemented (local JSON) | Versioned validated criteria, totals and per-course rule definitions |
| M02 | Local versioned intake, file fingerprints and incremental assessment | Implemented (local baseline) | Immutable snapshot and dependency-sensitive cache; no re-use of approvals |
| M03 | Source extraction and document provenance | Partial | Text, paragraphs, slides available; table coordinates, PDF page bounds, image/chart review and exact styles pending |
| M04 | Scientific claim extraction | Planned | Typed claim records with exact source-span anchoring, units and uncertainty |
| M05 | Claim-to-evidence binding | Partial | Explicit JSON/CSV paths today; map manuscript spans to dataset/run/columns and detect ambiguity |
| M06 | Deterministic evidence verification | Partial | Count checks today; add metric plug-ins and independent recalculation |
| M07 | Optional isolated reproduction | Planned | Explicit approved job, least privilege, resource caps, no secret or network access by default, reproducible run receipt |
| M08 | Scientific evaluation and local model advisory | Partial | Optional provisional local adapter; structured method/limitation criteria and empirical model evaluation missing |
| M09 | Instructor dashboard, revision history and export | Partial | Offline HTML and approval gate; interactive configuration, persistent review, private feedback and revision diff pending |
| M10 | Private instructor/student portal and roles | Planned | Authenticated course ownership, assignment, attempt receipt, feedback and permissions tests |
| M11 | LMS and private repository integrations | Planned | Authorized Moodle intake/feedback and optional Forgejo link or archive; no autonomous grade writes |
| M12 | Quality, security and operational evaluation | Partial | 20 Python tests, synthetic cohort and mocked dashboard tests; end-to-end scientific quality, privacy and operational gates pending |

**Architecture coverage indicator:** 2 implemented local baselines × 1 + 6 partial × 0.5 + 4 planned × 0 = **5/12 (41.7%)**. Equal-weight progress scoring is a planning heuristic for these twelve named modules, not a validated completion percentage, estimate of engineering effort, product accuracy, or time remaining. Freeze this inventory for comparison; future scope changes must be documented rather than changing the denominator silently. A single unit may take significantly longer than another.

## 4. Functional requirements and acceptance traceability

| ID | Requirement | Owner | Acceptance scenario |
|---|---|---|---|
| FR-01 | Configure approved title, research question, deliverables, template, deadlines, rubric version, weights and evidence mappings once per task | M01, M09, M10 | Invalid rubric rejected; valid assignment re-used without changing weights between attempts |
| FR-02 | Receive one authorized versioned submission bundle and receipt; preserve original files | M02, M10 | Distinct attempt IDs, identical original digest, receipt and rejected invalid archive |
| FR-03 | Identify and extract authorized source spans, tables and captions with exact locators | M03 | DOCX paragraph, table/cell coordinate, PPTX slide, PDF page; extraction failures explicitly represented |
| FR-04 | Extract supported claim types from free text and tables; retain exact citation to source | M04 | Labelled claims, repeated mentions and missed claims evaluated; hallucinated anchors rejected |
| FR-05 | Bind claims to the appropriate code version, run, dataset, metric definition and saved evidence | M05 | Wrong-run, missing run, unit mismatch and ambiguous matches never silently confirmed |
| FR-06 | Independently recompute supported numerical claims using validated input | M06 | Known confusion-matrix or per-example metric fixtures, tolerances, denominator and count checked |
| FR-07 | Optionally reproduce approved experiments in an isolated worker | M07 | Explicit authorization; blocked network/secret access; capped resource use; immutable run receipt |
| FR-08 | Review research-question alignment, methodology, interpretation and limitations with evidence-linked prompts | M08 | Advice cites an exact span; no unsupported claim accepted as a fact or automatic grade |
| FR-09 | Present exceptions and changes in a private instructor UI; distinguish confirmed, inconsistent, missing and human review | M09 | Previous revision visible; changed evidence re-evaluated; unchanged valid findings reused; approvals invalidated when relevant evidence changes |
| FR-10 | Approve and export feedback or score only as the instructor | M09, M10, M11 | Non-instructor denied; rubric/evidence change requires fresh approval; export exactly matches approved record |
| FR-11 | Offer a single private student submission/feedback channel | M10, M11 | Private portal or approved Moodle assignment; zero leakage between learners or courses |
| FR-12 | Provide reproducible evaluation, configuration and test evidence with each release | M12 | Versioned synthetic data, expected labels and CI results; limits and untested paths documented |

## 5. Data flow and contracts

Each record uses an explicit schema version. Identifiers are opaque and locally pseudonymous; real identity mapping is private. The user interface and model are not sources of truth for grades. Actual artifact bytes are stored only in the authorized deployment.

| Contract | Key fields | Producer → consumer |
|---|---|---|
| `AssignmentSpec` | assignment_id, approved_title, question, rubric_version, criteria, required_artifacts, metric_definitions | Instructor configuration → intake and rules |
| `SubmissionSnapshot` | submission_id, attempt_id, artifact descriptors (type, relative path, digest), declared commit/run, received_at | Intake → extractors and assessment |
| `EvidenceSpan` | artifact_digest, locator (paragraph / table-row-cell / slide / page), exact_excerpt, parser_version | Extractors → claim extractor / reviewer |
| `Claim` | claim_id, claim_type, source_span_id, exact_text, normalized subject/metric/value/unit, comparator, dataset/run hints, extraction status | Rule/model extractor → evidence binder |
| `EvidenceLink` | claim_id, evidence artifact digest and locator, run_id, commit, dataset version, mapping rationale, ambiguity status | Binder → validator |
| `Finding` | finding_id, criterion_id, claim_id, status, reported/observed values, allowed tolerance, computed definition, dependency digests, checker_version, rationale | Validator / reviewer prompts → review UI |
| `RunReceipt` | approved_job_id, commit/input hashes, execution environment, resource limits, exit status, outputs and log digests | Isolated worker → evidence binder (optional) |
| `ReviewDecision` | attempt_id, rubric_version, finding_id, instructor_id, human score or feedback, approved_at, evidence snapshot, decision revision | Instructor → export/private feedback |

A claim that cannot be bound to a unique evidence source, metric definition or matched run must be marked **human review** or **missing**, not confirmed.

### Finding semantics

- **confirmed:** one configured check matched the defined evidence and run. Not a statement about the entire paper, dataset authenticity or scientific validity.
- **inconsistent:** a comparable reported and observed value or required field conflicts, with exact evidence.
- **missing:** required artifact, claimed measurement or supporting evidence not supplied; absence is not evidence of failure.
- **human_review:** ambiguous extraction or binding, unsupported metric, methodological judgement or parsing problem.

Use integer counts exactly. For real-valued statistics, require a declared formula, unit, rounding precision and tolerance in the rule; do not silently convert incompatible measures. Cache keys include assignment/rubric/checker versions and evidence dependencies. Model interpretations and approval records do not enter the reusable mechanical-check cache.

## 6. Example: scientific claim → verification

This is a proposed **synthetic** test, not a real student record or a feature already implemented.

1. A manuscript's Methods/Results span states, “Random Forest test-set F1 is 0.95.”
2. The extractor records the exact sentence, model name, F1 definition if declared, test set, value and source locator. An unrecognized average (micro, macro, binary, weighted) remains unresolved.
3. The binder identifies a unique prediction file and matching labels, dataset split, run ID, model configuration and code commit.
4. For a defined binary positive-class F1, a validator computes `2TP / (2TP + FP + FN)`, with a documented zero-denominator policy. It compares the value at the paper's stated precision. If the calculated value is 0.87 under equivalent conditions, flag the discrepancy. A different averaging method or wrong run requires human review, not a false contradiction.
5. The dashboard displays the original sentence, observed number, source artifact, definition, matched run, check version and disposition.
6. The instructor judges whether the experiment and conclusion are scientifically appropriate and approves any feedback.

The **LLM proposes structured claims and advisory questions**. It does not decide whether a numeric claim is true. Deterministic services make supported comparisons; reviewers resolve ambiguous scope, scientific interpretation and final marks. Narrative and table claims for the same metric are compared independently so a consistent JSON/CSV pair cannot conceal a contradictory sentence.

## 7. Application, storage and integration architecture

| Boundary | Baseline / proposed choice | Reason |
|---|---|---|
| Core engine | Existing Python package and CLI | Preserve supported checks, tests and contracts |
| Local instructor UI | Proposed Python web interface (e.g. FastAPI with server-rendered HTML) serving local-only by default | A simple four-step workflow: configure → upload → review → approve |
| Storage | Proposed SQLite metadata plus private content-addressed artifact directory; optional PostgreSQL for approved multi-user deployment | Local installation first, explicit versioning and backup |
| Parsing | Existing read-only document adapters; future structured table/style parsers, optionally LibreOffice for authorized rendering | Avoid interpreting layout from text alone |
| Model | Optional local inference through existing Ollama adapter; select exact open model only after hardware/language/extraction tests | No compulsory inference subscription or transmitting restricted content |
| Experiment reproduction | Dedicated Linux worker (candidate Podman within separated execution environment) | Never execute untrusted code in the instructor process or on the host by default |
| Student submission | Local folder/file intake first; private Moodle assignment integration later, optional private Forgejo URL + immutable commit | Single versioned channel, institutional policy and authorization |
| Public code and participation | GitHub Issues, Projects, PRs, CI and tagged releases | Public development only; fictional examples and no private records |

These are design candidates, not a promise that every named technology is already installed, integrated or suitable for every institution. The project should use open-source dependencies and document exact versions and licenses when selecting them. Public code remains MIT-licensed. Private institutional processing is governed separately; software license cost is not the same as hosting cost.

### Planned source tree (logical packages, not yet all present)
```text
research_review/                 # existing public package; evolve in place
  intake/                        # safe snapshots, digests, dependency index
  documents/                     # parsers, tables, source spans
  claims/                        # normalized structured claim contracts
  evidence/                      # bindings and typed metric validators
  scientific/                    # local advisory and manual-review prompts
  orchestration/                 # batch jobs and revision invalidation
  review/                        # findings, decisions, approved exports
  ui/                            # local instructor workflow
  integrations/                  # private Moodle / Git adapters
  isolation/                     # approved external worker interface
  schemas/                       # versioned data contracts
tests/                           # unit, integration, acceptance, negative controls
examples/                        # synthetic fixtures only
docs/                            # architecture, ADRs, operations, evaluation
```
The existing module names need not be moved immediately. New interfaces should be introduced with regression tests; avoid a wholesale rewrite. Deployment scripts may be separated later from engine code.

## 8. Non-functional requirements and security

| ID | Design constraint | Evidence required before deployment |
|---|---|---|
| NFR-01 Privacy | Raw student materials, keys, grades and assessment results never enter public GitHub; local inference only unless explicitly authorized; student sees own records only | Cross-user/course access tests; log redaction; no unauthorized outbound connections |
| NFR-02 Integrity | Read-only originals; digest and version tracking; provenance for findings; instructor's decision bound to evidence snapshot | Changed artifact invalidates affected results and approvals; original bytes unchanged |
| NFR-03 Untrusted content | Student content and model output are untrusted data, not executable instructions; no model tool actions, system access or automatic external communication | Malicious document/prompt samples cannot trigger tools or unauthorized reads; exact-quote checking |
| NFR-04 Execution safety | Archive limits and path validation; isolated parser/worker as appropriate; deny network and mounted secrets by default; dedicated worker for optional code execution; explicit approval | Traversal/symlink/decompression/size/resource/cross-tenant tests; no execution of sentinel without approval |
| NFR-05 Reliability | Failed extraction or submission does not stop cohort; resumable jobs and explicit errors; reproducible pinned dependencies | Fault-injection and resume tests; no fabricated results |
| NFR-06 Usability | Four-stage instructor panel, exception-first view, plain feedback, accessible keyboard navigation, multilingual output as required | Instructor walk-through; accessibility tests; time/steps measured against manual baseline |
| NFR-07 Maintainability | Typed boundaries; narrow plug-ins; documented schemas; deterministic tests; backward compatibility or clear migrations | CI, versioned schema, change log and migration tests |
| NFR-08 Audit and retention | Role-scoped logs, retention and deletion policy, backups; no sensitive full-text logs by default | Approved retention policy and backup/restore test; access audit trail |

**Trust boundaries:** public contributions and student uploads are untrusted. Local model prompts receive only bounded selected text and never author rubric changes, approve findings, execute commands, call external services or assign grades. File location and digest identify evidence; they do not authenticate that the original data are truthful. Sandbox isolation alone is not an absolute security guarantee: institutional execution requires threat modelling and approval. Treat publication clearance and student-data processing policy as operational gates.

## 9. Evaluation framework: distinguish software testing from research claims

Baseline confirmed at the public release commit: 20 Python unit tests, one mock-DOM JavaScript workflow test and 143 configured criterion comparisons across 13 fictional submissions matched expected scoped outcomes. An unchanged batch reused 143 checks; a three-submission revision rechecked 14 and reused 129. These are controlled fixtures, not an estimate of manuscript-level understanding, accuracy on real students or instructor time saved. The negative-control case S13 states 20/20 in prose while JSON/CSV agree on 18/20; v0.1.0 does **not** detect that narrative conflict.

| Metric | Measurement protocol | Release gate / interpretation |
|---|---|---|
| Claim extraction precision | Matched correctly extracted supported claims ÷ all extracted supported claims, with matching criteria fixed before testing | Report independently on held-out labelled documents; report errors by type |
| Claim extraction recall | Matched correctly extracted supported claims ÷ all labelled in-scope claims | Missing claims matter; never claim exhaustive extraction |
| Evidence binding correctness | Correct source/run/metric links ÷ links attempted; report abstentions and coverage separately | Ambiguous or wrong-run links must not yield confirmed |
| Mechanical verification correctness | Correct status by labelled supported check; independently recalculate known metrics | All deterministic regression cases must pass, including malformed/missing/wrong-run and metric-definition differences |
| False confirmation rate | Incorrect confirmed findings ÷ all confirmed findings; report numerator/denominator, or not measured when denominator zero | No false confirmations in critical deterministic fixtures; empirical rates with uncertainty for model-assisted path |
| Expert agreement | Independent reviewers label method/interpretation findings; record agreement and adjudication | Advisory only, not automatic grades; validate on consented or synthetic material |
| Incremental work | Rechecked vs reused checks and elapsed processing; compare first, unchanged, one-file change and rubric change | Expected dependency invalidation and fresh approval enforced |
| Instructor effort | Same fictional cases manually and assisted, counterbalanced where possible; measure time, errors and decisions | Report time and quality separately; not a claimed reduction before measurement |
| Privacy/isolation | Adversarial fixtures and access tests | No unauthorized access or execution in required cases; publication/data clearance before real pilot |

Define metric scope, matching and tolerance before evaluating models. Labelled development and held-out evaluation documents must be separated; no duplicated test cases. Use synthetic, public-licensed, or explicitly authorized non-public data. Freeze model and checker versions, retain outputs and disclose failures. Numerical targets for model precision/recall should be agreed after a baseline and must be presented as targets, never results. A version cannot move toward real grading on the basis of synthetic test success alone.

## 10. Incremental delivery plan and release gates

The original [roadmap](roadmap.md) describes historical plans. This architecture proposes re-prioritizing the next work around manuscript-level evidence before institution-wide integration. Version designations below are planning milestones, not published tags or promised dates.

| Milestone | Deliverable | Exit criteria |
|---|---|---|
| v0.1.0 (released) | Configurable mechanical engine, local batch, offline dashboard, public synthetic demo and trailer | Existing tagged prototype; keep tag immutable |
| v0.2.0 | **Claim extraction & structured evidence**: source spans, tables, typed claim schema, extraction/binding negative controls | Detect S13 for in-scope numeric claims; no unsupported confirmations; held-out extraction metrics and limitations saved |
| v0.3.0 | Verified metric plug-ins and reproducibility boundary | Independently recompute representative metrics; wrong-run and mismatch tests; optional worker gated by security tests |
| v0.4.0 | Practical local instructor panel | Configure rubric, upload local files, inspect evidence, approve feedback, export; compare revisions; synthetic usability pilot |
| v0.5.0 | Authorized private student submission/feedback workflow | Role separation, attempt history, approval and feedback round trip; optional Moodle adapter only with authorization |
| v1.0.0 | Stable documented deployment, only when readiness is demonstrated | Agreed quality/security gates, empirical evaluation, instructor pilot, accessible UI, documented limitations and operations |

Develop small testable slices. Begin with [issue #8](https://github.com/faezehsajadi/student-research-assessment-agent/issues/8): extract an exact manuscript/table span and bind it to the same run and metric as the evidence. First implement the schema plus a deterministic negative-control test and baseline numeric extractor; introduce optional local language-model extraction behind the same interface afterward. This keeps model choices replaceable and allows objective comparisons.

## 11. Architecture decision records and contribution

| ADR | Decision | Rationale |
|---|---|---|
| ADR-01 | Local-first modular monolith before distributed services | Low operating burden and easy independent testing |
| ADR-02 | Typed claim extraction separate from deterministic verification | LLM cannot be trusted to silently validate its own inference; evidence can be inspected |
| ADR-03 | Human approval is the only authority for feedback and scores | Preserves instructor responsibility, prevents automatic grading |
| ADR-04 | Immutable versioned snapshots and dependency-sensitive cache | Reduces repeated checks without reusing grades or stale evidence |
| ADR-05 | Public repository contains only synthetic materials | University confidentiality; private workflow and public collaboration remain separate |
| ADR-06 | Optional isolated runner separate from parsing and review | Student code remains untrusted; safe execution is explicit and separately tested |

New issues should name a module, requirement ID, example inputs, expected finding/status, privacy boundary and measurable acceptance test. Contributors should use synthetic data; proposals and tests are welcome without a university account. See [CONTRIBUTING.md](../CONTRIBUTING.md) and [SECURITY.md](../SECURITY.md). Scope or architecture changes require a new document revision and a recorded decision. Released source archives are historical and must not be rewritten to represent future functionality.

## 12. Immediate next engineering task

**M04 / FR-04 and M05 / FR-05 — manuscript claim extraction and evidence linking.** Build one vertical slice from a simple DOCX or Markdown claim to a verified count, without any real student content. Use negative control S13, save source span and evidence binding, demonstrate the detected conflict, and measure unsupported and missed claims before extending to other metrics or UI integration. Keep the existing v0.1.0 release and tests intact.
