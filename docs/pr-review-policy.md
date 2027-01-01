# Evidence-based pull request acceptance policy

**Status:** Maintainer review procedure; not a claim that every gate is automatically enforced by GitHub.
**Scope:** All contributions, whether written manually, with AI assistance, or adapted from third-party code. The goal is justified trust in a specific change, not detection of AI-generated text. A passed test, signed commit, reputable contributor or automated review is useful evidence but does not establish that code is safe or bug-free.

## Five-stage review

### 1. Change and provenance review (before execution)
- Record the PR number, base and head commit SHAs, scope, expected behavior, origin of reused code and license compatibility. Disclose material AI assistance, if applicable; the contributor remains accountable for understanding and maintaining the change.
- Inspect the full diff, including tests, build/install scripts, dependency manifests, configuration and CI/workflow changes. Review new permissions, filesystem access, subprocesses, network requests, dynamic evaluation and unexpected generated/binary files. Check that the change is necessary and consistent with the project architecture.
- Do not approve a PR merely because its description, contributor history or tests look convincing. Stop on unexplained or out-of-scope changes.

### 2. Security and supply-chain review
- Assess how the change handles untrusted documents and metadata, paths/symlinks, resource limits, parser errors, data exposure and instructor approval. Identify code-execution, injection, privilege escalation and secret exposure risks where relevant.
- Review dependencies, versions, licenses, and vulnerability/secret-scanning findings; run applicable static analysis (e.g. CodeQL or another supported scanner) where available. Record tool, result, version and scope; a missing scan is not a pass. Add manual checks or block changes with unresolved material risk.
- Treat build scripts, test fixtures, CI configuration, external actions and downloaded artifacts as untrusted. Do not execute fork code in a privileged `pull_request_target` workflow. Use least-privilege tokens, no secrets for untrusted PRs, and trusted/pinned tooling.

### 3. Isolated execution
- Only after stages 1–2 permit execution, use a disposable isolated VM or appropriately secured runner with minimum privileges, no production credentials, no real student data or personal files, and restricted network access. A Python virtual environment alone is not a security boundary.
- Check out the reviewed commit or verified prospective merge tree; verify the checkout and dependencies. Use synthetic fixtures only. Do not run newly submitted code on the instructor's personal machine. If isolation is unavailable, do not execute; defer acceptance.
- Record execution environment, exact revision, commands and outputs. A software prototype must never automatically execute student submissions.

### 4. Independent functional and adversarial regression tests
- Reproduce the claimed bug or missing capability on the base version where feasible, then demonstrate the expected behavior at the candidate revision. Run the existing suite and relevant CLI/dashboard and synthetic-cohort acceptance tests.
- Add independent tests not supplied by the contributor: malformed, empty, boundary, duplicate and unexpected inputs; negative controls; relevant security and regression cases. Match actual records and outcomes to acceptance criteria, not just totals or screenshots. Record failures and residual limitations, and request changes when necessary.
- For documentation-only changes, mark executable stages not applicable with a reason; review links, consistency and accuracy. Do not represent an unrun test as successful.

### 5. Verified merge and post-merge check
- Confirm all applicable gates passed and material findings are resolved. Record reviewer judgment, remaining limitations and the base/head SHA, associated CI checks and exact tested candidate/merge tree when available. Any change to reviewed code or base requires reassessment and relevant retesting; do not merge an unreviewed newer revision.
- Require explicit maintainer approval; green CI does not replace review. Merge only the expected head revision and verify the resulting merged tree matches the tested contents where a prospective tree was prepared.
- Check resulting main-branch CI; record outcome and merge SHA. If post-merge checks fail, halt further releases, investigate, and revert or repair through the maintainer's approved process. Never silently mark a failure as passed.

## Decision record

Each review must record at least:

- PR ID, base/head SHA, and exact tested revision; reviewer and date.
- Scope, provenance/license/AI assistance disclosures (or unknown), relevant threat boundaries and security findings.
- Isolation conditions, test commands, counts of passing/failing checks, expected and actual results; scans performed, skipped or unavailable.
- Status for each stage: PASS, FAIL, BLOCKED or N/A with rationale. FAIL/BLOCKED on a material criterion prevents merge. N/A must be justified.
- Decision: approve, request changes, or defer; remaining limitations; merge SHA and post-merge CI status if merged.

The record may be a PR review or linked report containing synthetic or redacted evidence only. Do not publish private vulnerability details, student submissions, credentials or institutional material. See [SECURITY.md](../SECURITY.md) for security boundaries.

## References

- [GitHub: Secure use of GitHub Actions](https://docs.github.com/en/actions/reference/security/secure-use)
- [GitHub: Secure use of pull_request_target](https://docs.github.com/en/actions/reference/security/securely-using-pull_request_target)
- [GitHub: Security features](https://docs.github.com/en/code-security/getting-started/github-security-features)
