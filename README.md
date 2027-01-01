# Student Research Assessment Agent

**A local-first, evidence-based assistant for instructors assessing student research projects.**

Research assessment should distinguish what a submission claims, what the evidence supports, and what still requires expert judgement. Student Research Assessment Agent turns an instructor-defined rubric and a local submission folder into a traceable draft report. It does not determine a final grade or execute submitted code.

![Horizontal system architecture](docs/architecture.svg)

The [Software Architecture Document (SAD)](docs/software-architecture.md) describes the target product, current baseline versus planned modules, functional and security requirements, evaluation gates and incremental releases. See the [horizontal product architecture](docs/product-architecture.svg). The target is a design, not a claim that the full product is implemented.

## Try the public demo

[**Open the interactive demo and animated trailer**](https://faezehsajadi.github.io/student-research-assessment-agent/)

Explore a fictional submission through intake, evidence checks, instructor review and the results dashboard. No account or installation is required. The web demo uses synthetic records; the local assessment engine is the software prototype. Actual university data must remain private.

**Want to help?** Start with the [good first issues](https://github.com/faezehsajadi/student-research-assessment-agent/issues?q=is%3Aissue+is%3Aopen+label%3A%22good+first+issue%22), or suggest a small improvement in an issue. Please use fictional fixtures, explain the evidence checked, and include a test for changes to assessment logic.

## Assessment Pipeline — visual walkthrough

[![Four-stage public test workflow](docs/assessment-pipeline.svg)](docs/assessment-pipeline.md)

[Explore inputs, processing, human review and results](docs/assessment-pipeline.md) · [GitHub Projects board](https://github.com/users/faezehsajadi/projects/2/views/1). The illustrated public dataset is fictional; the operational instructor dashboard runs locally.

## What is implemented in v0.1

| Module | Capability |
|---|---|
| Safe intake | Checks required files and safe relative paths; fingerprints reviewed files with SHA-256 |
| Read-only extraction | Text/Markdown, DOCX paragraphs, PPTX slide-file text, optional PDF page text |
| Deterministic validators | Expected metadata, agreement between manifests and claims, exact section-label line presence (not style validation), CSV row counts and counts of matching outcomes; duplicate and run-ID checks |
| Optional local-model advice | Offline-compatible Ollama chat interface; explicit opt-in; verifies quoted excerpts and labels all advice as human review |
| Evidence register | Confirmed, inconsistent, missing and human review, with source locations and actionable suggestions |
| Instructor report | JSON, Markdown and an offline HTML dashboard with filtering, manual scores and explicit approval before CSV download |

**Important boundaries:** file presence and matching saved counts do not establish that a study is correct or reproducible. Heading checks do not validate Word layout. The approach does not check the authenticity of experimental logs, scientific conclusions, authorship, plagiarism, references or journal compliance. The isolated reproduction runner in the architecture is planned, not implemented. No external model or local model is contacted by default; no actual student experiment is run.

## Project management

See [open issues](https://github.com/faezehsajadi/student-research-assessment-agent/issues) for contribution tasks organized around the [architecture and roadmap](docs/roadmap.md). The planned reproduction runner is separate from the implemented prototype.

## End-to-end open-source workflow

The [optimized private teaching workflow](docs/open-source-workflow.md) uses Moodle for submissions/feedback, optional private Forgejo repositories, LibreOffice and Zotero. It eliminates email attachments and repeated checks by design; the local batch coordinator is implemented, but the live institutional connector remains planned.

Run a synthetic cohort in one command:

```bash
python -m research_review.batch --manifest examples/cohort.json --rubric rubrics/generic_research_project.json --output reports/cohort
```

Open `reports/cohort/index.html`. First run: 22 checks evaluated; unchanged second run: 0 evaluated, 22 reused. Changed evidence invalidates dependent checks. Draft findings are cached per submission; approvals and grades are never reused.

## Quick start

Python 3.10+; the core does not require third-party packages. From the repository root:

```bash
python -m research_review --submission examples/complete --rubric rubrics/generic_research_project.json --output reports/complete
python -m research_review --submission examples/inconsistent --rubric rubrics/generic_research_project.json --output reports/inconsistent
```

Open `reports/inconsistent/review.html` locally in your browser. No server or network access is required. Use `python3` instead of `python` if needed on Linux. Optional package install: `python -m pip install -e .`. Optional PDF extraction requires Linux and the audited pypdf 7.4.2 release (with pinned typing-extensions 4.16.0 for Python 3.10 only). Install the hash-verified wheel with `python -m pip install --only-binary=:all: --require-hashes -r security/pdf-requirements.txt`. The core works without PDF support. On other platforms, or when resource limits cannot be applied, PDF criteria go to manual review. See [PDF resource boundaries](#pdf-resource-boundaries).

## Worked example (synthetic, not student records)

Two fictional submissions contain the same 20 saved observations, of which 18 passed.

| Example | Confirmed checks | Inconsistent | Missing | Human review |
|---|---:|---:|---:|---:|
| Complete | 9 | 0 | 0 | 2 |
| Inconsistent | 7 | 1 | 1 | 2 |

In the inconsistent example the claim says 20/20 passed, while the evidence contains 18/20. A reference export is also missing. The scientific method and interpretation remain human-review items in both submissions.

- [Complete review (Markdown)](examples/reports/complete/review.md)
- [Inconsistent review (Markdown)](examples/reports/inconsistent/review.md)
- [Machine-readable review](examples/reports/inconsistent/review.json)
- [Example dashboard source](examples/reports/inconsistent/review.html) (download and open locally; GitHub's HTML viewer does not run the dashboard).

The synthetic fixture generator is supplied for reproducibility, but the agent reads the saved results; it does not execute the generator.

## Review a real project locally

1. Make a private copy of the submitted materials in an authorized local folder.
2. Copy and customize the [generic rubric](rubrics/generic_research_project.json) outside the public repository. Replace the approved title, filenames, required criteria and weights. Keep rubric weights aligned with the instructor's established grading policy.
3. Prepare structured claims (JSON) and saved outputs (CSV) using the expected fields. A missing claim is marked missing, not measured. Each `metric` check is an explicit mapping from a reported count to an evidence file, not automatic interpretation of prose.
4. Run the same command with the private submission and rubric paths and a private output folder outside the submission.
5. Read the report. Enter final points in the dashboard and approve them before downloading CSV. Review suggested automatic mechanical credit; it is never applied as a final grade. All actual grade values are entered by the instructor.

### Rubric criteria

| Kind | Required keys after id, label, kind, points |
|---|---|
| file | path |
| bibliography | path to a .bib or .ris export |
| field_equals | path, key, expected |
| fields_match | path, key, other_path, other_key |
| section | path, heading |
| metric | path, claims_path, claim_key, metric (row_count or count_equals); count_equals needs column and value; optional unique_key, run_key, allowed_values |
| manual | no additional keys |

`auto_points: true` is an explicit rubric choice for objective checks only. Otherwise the suggested score is blank. Every criterion requires human review before grading. The provided 100-point rubric is an illustrative example; it is not a university rubric.

### Checking reference fields

This criterion leaves the suggested score blank even when `auto_points` is enabled.

```json
{"id":"reference_fields","label":"Reference fields","kind":"bibliography","path":"references.bib","points":0}
```

Each record needs a nonempty title, author and year for this check. In RIS the corresponding tags
are `TI`/`T1`, `AU`/`A1` and `PY`/`Y1`. Multiple RIS authors are expected. A duplicate single-value
field makes the check inconsistent. The report identifies the first ten affected records by
number and counts any others without copying their values.

Use RIS records between `TY` and `ER`, optionally followed by a final empty `EF` marker.
BibTeX entries can have braced, quoted or numeric values. The checker skips `@comment` blocks.
Unsupported syntax such as BibTeX macros or concatenation requires human review. If the export
changes during the check, review a stable copy. Source authenticity remains unverified.
The example rubric's `file` criterion still checks presence only.

### Optional offline AI advisory mode

The default review works entirely without AI. If you have a verified local Ollama model already installed and are authorized to process these excerpts locally, configure its server for offline operation and verify that it cannot forward content to a cloud provider. The adapter contacts only loopback `127.0.0.1:11434`, does not use configured proxies, does not load models, and does not provide tools to the model. Do not choose a cloud model.

```bash
python -m research_review --submission examples/complete --rubric rubrics/generic_research_project.json --output reports/advice --ollama-model YOUR_LOCAL_MODEL --allow-local-ai
```

Only bounded excerpts from instructor-selected `ai_documents` are sent to that local service. All resulting advice is labelled provisional and validated for exact quoted source text. An exact quote does not validate an interpretation. Model response failures are reported, never converted into grades. The integration follows [Ollama's structured-output interface](https://docs.ollama.com/capabilities/structured-outputs); a live model has not been tested for this release.

## Privacy and contribution

**Never commit real student names, submissions, grades, credentials, or university data.** This repository contains code, generic rubrics and fictional fixtures only. Keep any real review report private; read [SECURITY.md](SECURITY.md) before use.

Public contributions can start with independent regression tests, document adapters, validators, a rubric editor and accessibility improvements. See [CONTRIBUTING.md](CONTRIBUTING.md), [roadmap](docs/roadmap.md), and [starter issues](docs/starter-issues.md). A separate Research Artifact Checker could eventually provide reusable reproducibility validators; it is not a dependency of this prototype.

## Acceptance testing

The [synthetic cohort acceptance test](docs/acceptance-test-v0.1.md) exercises 13 fictional submissions and 143 explicitly labelled criterion outcomes, incremental review and rubric invalidation. All configured checks matched; the negative control exposed an important limitation: manuscript-prose claims are not yet extracted and compared with JSON/CSV results.

## Development and tests

```bash
python -m unittest discover -s tests -v
python -m research_review --submission examples/inconsistent --rubric rubrics/generic_research_project.json --output examples/reports/inconsistent
node tests/dashboard_logic.js  # optional mock-DOM JavaScript test
python tests/acceptance_cohort.py --output /tmp/assessment-acceptance  # empty output directory
```

Tested with Python 3.12.16 on Linux. Twenty Python tests and the mock-DOM JavaScript workflow test passed; the real-browser smoke test is included but could not run in the build environment because Chromium was unavailable. No live student data or optional live AI model was tested.

Maintainer: Faezeh Sadat Sajadi. Licensed under the [MIT License](LICENSE).


## PDF resource boundaries

PDF parsing is performed in a separate Linux worker process, not in the review process. Only a bounded, private temporary snapshot is provided; the original document remains unchanged. The trusted installed worker is staged as a read-only script under a fixed filename, launched by an absolute interpreter path with fixed arguments and no shell. No submission path or supplied script is used as a command. The worker uses the pinned pypdf version and applies hard OS ceilings before importing it:

| Limit | Budget |
|---|---:|
| Input file | 20 MiB |
| Pages | 100 |
| Total extracted UTF-8 text | 2 MiB |
| Worker address space | 512 MiB |
| Worker CPU time | 8 seconds |
| Parent wall-clock timeout | 12 seconds |
| Worker output file | 16 MiB |

Encrypted, oversized, malformed or timed-out files, unavailable limits, incompatible dependencies and abnormal worker exits cannot provide partial evidence; they require manual review. Unsupported platforms fail closed rather than parsing in the parent. Worker input/output are temporary and no user credentials are passed in its environment.

The version pin addresses [GHSA-vxwm-8m4v-3m2w](https://osv.dev/vulnerability/GHSA-vxwm-8m4v-3m2w); periodic dependency audits and review are still necessary. This resource-bounded subprocess is **not a full filesystem/network sandbox**. For untrusted submissions, run the application inside a separate disposable, least-privilege environment with no account credentials, network or shared personal files. Resource limits do not establish that a parser or document is malware-free.
