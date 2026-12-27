# Optimized open-source student–instructor workflow

**Purpose:** move from email attachments and repeated individual reviews to one private submission channel, incremental automated checking, exception-based instructor review and versioned feedback. The approved [review-engine architecture](architecture.svg) remains the inner pipeline. The following diagram describes the proposed end-to-end system, not a deployed university service.

```mermaid
flowchart LR
    A[Instructor creates assignment and rubric once] --> B[Moodle: single private assignment portal]
    C[Student submits versioned artifact bundle] --> B
    B --> D[Immutable snapshot plus pseudonymous ID]
    D --> E{Changed rubric or evidence?}
    E -->|New or changed| F[Batch review agent: relevant checks only]
    E -->|Identical version| G[Reuse existing draft evidence]
    F --> H[Cohort exception queue]
    G --> H
    H --> I[Instructor validates findings and approves feedback]
    I --> J[Moodle private feedback and resubmission]
    J -->|New revision| C
    I -->|Explicit grade approval| K[Approved grade export]
```

## Selected open-source stack

| Role | Tool | License and design choice |
|---|---|---|
| Single student/instructor portal — assignment, rubric, submission and private feedback | [Moodle LMS](https://moodledev.io/general/license) | GPL-3.0-or-later for current Moodle; the assignment portal remains the single system of record. Use [Assignment](https://docs.moodle.org/503/en/Assignment_activity). |
| Private revision-controlled code, when required | [Forgejo](https://forgejo.org/) | [GPL-3.0-or-later](https://forgejo.org/imprint/). Use an institutional, private repository and explicit commit ID. A code archive in the assignment is sufficient when a Git service is unnecessary. |
| Manuscript, slides and spreadsheets | [LibreOffice](https://www.libreoffice.org/licenses/) | MPL/LGPL and other open-source component licenses. Use supplied templates and open formats; document layout needs separate verification. |
| References | [Zotero](https://github.com/zotero/zotero/blob/main/COPYING) | AGPL-3.0; student supplies RIS/BibTeX export through the portal, not by email. |
| Assessment orchestration and local reports | This MIT-licensed Python application | Deterministic validators, a private cohort queue, read-only extractors and explicit instructor approval. No proprietary service is required for the implemented workflow. |
| Optional AI inference | [Ollama](https://github.com/ollama/ollama/blob/main/LICENSE), locally and offline | MIT runtime. A fully open [OLMo 2](https://allenai.org/olmo2) model is a candidate for synthetic validation; choose a model and exact release only after evidence-quality, language and hardware tests. Never forward real student files to a model service without authorization. |
| Future isolated experiment service | [Podman](https://github.com/podman-container-tools/podman/blob/main/README.md) inside a dedicated Linux worker | Apache-2.0 engine. Container isolation alone is not a guarantee for hostile code; require network restrictions, dedicated workers, resource caps and explicit execution approval. Not part of the implemented prototype. |

**GitHub is the public development forge, not the operational student portal.** Keep public issues, synthetic fixtures and code there. No GitHub account, commercial AI subscription, Google Drive, Gmail, or Microsoft Office is required for the proposed private assessment workflow. Existing institutional LMS/grade requirements take precedence; Moodle/Forgejo deployment and connectors require institution authorization and infrastructure. Software may be free to license but hosting and operations have costs.

## End-to-end workflow

1. **Configure once:** the instructor defines assignment ID, approved topic per student, template, deadline, rubric version, required artifacts, expected evidence keys, and feedback rules. Reuse the same versioned criteria for that assessment unless an instructor formally changes them.
2. **One submission:** students submit a versioned bundle via Moodle, optionally referencing a private Forgejo commit. Required manifest: pseudonymous submission ID, approved title, run ID, report, slides, source, data availability statement, metrics, saved results, reference export. Moodle acknowledges receipt. No attachments repeated by email.
3. **Intake:** a read-only integration obtains an authorized submission snapshot and SHA-256 file fingerprints. Never collect other course data. Isolate malformed files; an individual failure must not halt the entire cohort.
4. **Incremental review:** verify required artifacts and structured claims in batch. Cache criteria by instructor rubric, checker version and fingerprinted dependencies; unchanged checks reuse draft evidence only. Changes to rubric, checker or relevant files invalidate the corresponding checks. Do not reuse grades, approvals, AI interpretations or another student's report.
5. **Exception-first dashboard:** group missing artifacts, inconsistent claims and manual-review requirements. Compare revisions and show evidence locations. The instructor works from the exception queue rather than reading every unchanged file again.
6. **Feedback and revision:** after instructor approval, feedback is returned privately in Moodle. Students see what must be corrected and submit a new attempt. Review only changed evidence; keep previous attempts and findings traceable. Do not bypass assignment deadlines or policies.
7. **Final score:** instructor confirms each score; export and publish only the approved result to the institution's authorized gradebook workflow. No automatic grading or autonomous communication.

## What already works (local demonstration)

```bash
python -m research_review.batch --manifest examples/cohort.json --rubric rubrics/generic_research_project.json --output reports/cohort
```

Run it again with the same inputs. The synthetic cohort contains two submissions, each with 11 criteria; first run evaluates 22 criteria, second run evaluates zero and reuses 22 draft findings. Modify one evidence file in a *copy* of the example and only dependent checks are re-evaluated. Changes to rubric or checker invalidate cached results. The private HTML cohort index links to individual draft reports. The demonstration does not send or receive email, fetch any university data, execute submitted code, invoke AI or write the LMS.

**Integration status:** local intake/queue/caching are implemented and tested. Moodle account integration, automatic snapshot intake, server-side role permissions, private feedback posting and controlled grade export remain planned features. Do not describe the local prototype as a live Moodle deployment.

## Accuracy and efficiency acceptance plan

| Measurement | Proposed verification |
|---|---|
| Numerical exactness | Independently labelled synthetic count/claim pairs; include missing, duplicate, wrong-run, malformed and changed-version cases. Compare reports to expected labels. |
| Unsupported confirmations | Count incorrect confirmed statuses divided by all confirmed statuses on labelled fixtures. Treat absent evidence as missing or human review, never as confirmed. |
| Model advice quality | Two independent human reviewers label scientific findings; measure agreement, precision/recall of flagged issues, source-quote validity, and rejected unsupported advice. Do not use model output for final grades. |
| Rework reduction | Run unchanged, single-file-change, rubric-change and full replacement sequences; log rechecked and reused criteria and elapsed review time. |
| Isolation & reliability | Verify private cohort separation, rejection of unsafe paths, mixed-run detection, approval requirements, revision traceability and no failure propagation. |
| Human review burden | Compare time spent on baseline manual evaluation versus exception-first review for identical fictional cases. Track errors separately so faster review is not mistaken for better accuracy. |

No experimental accuracy or workload reduction claim is made beyond the tested synthetic checks. A measured comparison with human reviewers is required before any real deployment.
