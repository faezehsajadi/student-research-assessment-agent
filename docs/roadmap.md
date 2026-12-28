# Roadmap

> **Architecture update (28 December 2026):** [Software Architecture Document](software-architecture.md), section 10, proposes the next release sequence, prioritizing manuscript claim extraction and evidence linking before institution-wide integration. The v0.1.0 baseline and the original work items below are retained for traceability. The immediate vertical slice is [issue #8](https://github.com/faezehsajadi/student-research-assessment-agent/issues/8).
## v0.1 — implemented prototype
- [x] Instructor-configured rubric and objective checks
- [x] Safe-path intake and file fingerprints
- [x] Saved CSV/JSON claim comparison, version/run check
- [x] Markdown, DOCX/PPTX text adapters; optional PDF adapter
- [x] Optional local-model adapter and provisional evidence-quote validation
- [x] Offline draft dashboard and human-approved CSV
- [x] Synthetic fixtures, regression tests, contribution docs

## v0.2 — single-channel student submission and incremental review
- [x] Local cohort manifest, batch review, evidence fingerprints and dependency cache
- [x] Cohort exception-first index and version-specific reports
- [ ] Moodle authorized assignment/attempt intake adapter
- [ ] Private feedback approval and resubmission round trip
- [ ] Evaluate false confirmations, human agreement and reduction in repeated work
- [ ] Rubric editor with weighting validation and clear separation of objective/human criteria
- [ ] Robust Word template style and layout checks
- [ ] Table/cell-level extraction with coordinate and provenance
- [ ] RIS/BibTeX parser and reference-list cross-check
- [ ] Configurable claim-to-evidence mappings from structured report tables
- [ ] Accessibility and multilingual feedback

## v0.3 — optional reproduction module
- [ ] Isolated runner with explicit permission, resource caps, no secrets, and deny-by-default networking
- [ ] Immutable run manifest and saved results
- [ ] Compare reproducible saved counts with claims without conflating execution success with method validity

## v0.4 — instructor workflow
- [ ] Local folder selection and rubric builder
- [ ] Compare successive submissions and maintain review history
- [ ] Instructor-controlled score and feedback export, no autonomous LMS writes
