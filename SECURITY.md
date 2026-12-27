# Security and privacy
- Keep private inputs, real review outputs, identity information and grades outside the public checkout.
- Treat all student documents, metadata, logs and source code as untrusted input.
- The core reads configured files without executing student code. It blocks traversal and symbolic links and applies size limits. These checks are **not** a hardened sandbox or full malware scanner; use appropriate isolation for untrusted submissions. PDF parsing is optional and complex files should be reviewed in isolation.
- Optional AI processing only occurs after explicit opt-in and uses a loopback endpoint. A local server's configuration remains the instructor's responsibility: confirm offline operation and appropriate authorization before processing confidential text.
- Model content cannot trigger tools, grade updates or network calls in the reviewer. Exact-quote checks reduce unsupported attribution but do not confirm model reasoning.
- Reports are private files. Opening the generated static HTML operates locally; export requires a manual decision. Do not share a private report or use this prototype as high-stakes autonomous grading software.
- The application does not include code execution, sandboxing infrastructure, account authentication, an LMS service, or production deployment security.
- Report suspected vulnerabilities with synthetic examples; do not publish private student data or credentials.
