# Security and privacy
- Keep private inputs, real review outputs, identity information and grades outside the public checkout.
- Treat all student documents, metadata, logs and source code as untrusted input.
- The core reads configured files without executing student code. It blocks traversal and symbolic links and applies size limits. These checks are **not** a hardened sandbox or full malware scanner; use appropriate isolation for untrusted submissions. PDF parsing is optional and uses a separate Linux worker with enforced input/page/text/address-space/CPU/output and wall-clock limits. A missing audited dependency, unavailable limits or failed worker yields manual review; there is no in-process fallback. This does not isolate a compromised parser from the filesystem or network, so untrusted files still require a disposable restricted environment.
- Optional AI processing only occurs after explicit opt-in and uses a loopback endpoint. A local server's configuration remains the instructor's responsibility: confirm offline operation and appropriate authorization before processing confidential text.
- Model content cannot trigger tools, grade updates or network calls in the reviewer. Exact-quote checks reduce unsupported attribution but do not confirm model reasoning.
- Reports are private files. Opening the generated static HTML operates locally; export requires a manual decision. Do not share a private report or use this prototype as high-stakes autonomous grading software.
- The application does not include code execution, sandboxing infrastructure, account authentication, an LMS service, or production deployment security.
- Report suspected vulnerabilities with synthetic examples; do not publish private student data or credentials.

## Untrusted contributions
All code contributions are subject to the [five-stage PR acceptance policy](docs/pr-review-policy.md). Review proposed code and its build/CI configuration before execution; use isolated test environments with synthetic inputs and least privilege. Green CI or AI-assistance disclosure alone does not establish safety. These procedural safeguards do not constitute a complete malware detection system or an automatically enforced branch ruleset.
