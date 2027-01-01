# Automated security checks

The repository uses CodeQL (GitHub default setup), Semgrep Community Edition and OSV-Scanner as complementary checks.

- **CodeQL:** GitHub code scanning for Python, JavaScript/TypeScript and Actions. Findings appear in the Security tab.
- **Semgrep CE:** runs the public `p/default` rules on checked-out source, including tests and synthetic examples. Metrics and inline suppression are disabled; findings or scan errors fail the check. The engine is version-pinned; the public ruleset and transitive scanner packages can change.
- **OSV-Scanner:** scans supported repository manifests/lockfiles plus a temporary, fully versioned dependency-resolution snapshot of the current build dependency and optional PDF extra (pypdf 7.4.2 pinned after the initial OSV finding). The snapshot is resolved using wheel metadata only, without installing project dependencies or building the project. Its coverage represents the selected build version and both reviewed PDF dependency pins, including typing-extensions required on Python 3.10. It does not represent every possible build dependency version. Dependency declaration changes intentionally require review of the audit configuration. The official scanner binary is release-version and SHA-256 pinned.

The workflow runs on pull requests, pushes to main, a weekly schedule, and manual dispatch once available on the default branch. Each job has read-only repository permission, no repository secrets, no persisted checkout credentials, and a GitHub-hosted runner. Neither job runs project source or submission scripts. The existing test workflow is separate. Network requests to public rule/package/advisory sources are needed; public code is analyzed on the runner, not uploaded to a scanner SaaS.

Inspect results in the Actions tab. A failed scanner or unresolved dependency audit is not a pass. Review findings (including false positives) before accepting changes. These scans do not certify absence of malicious code or substitute for human review, dependency provenance checks, isolated tests, or authorization. Before requiring these new checks in the main branch ruleset, verify successful workflows and review the baseline findings. No branch protection bypass is authorized.

Only synthetic public artifacts belong in this repository. Do not send private research, student records, credentials, or unpublished work to external scanning services.

The PDF integration tests install only the official wheels pinned by both version and SHA-256 in security/pdf-requirements.txt. CI executes synthetic fixtures with OS resource limits; the scanner job itself only resolves metadata and does not install project dependencies.
