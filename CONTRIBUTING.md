# Contributing
This project welcomes small, independently testable contributions by researchers, instructors, and developers.

1. Choose an open issue or propose a narrowly scoped improvement.
2. Fork the repository and create a feature branch.
3. Add or update a synthetic fixture and regression test. Do not use real student work, private university materials, or confidential data.
4. Run `python -m unittest discover -s tests -v` and, for dashboard changes, `node tests/dashboard_logic.js`.
5. Open a pull request describing the behavior change, acceptance criteria, tests, limitations and privacy implications.
6. The maintainer applies the [five-stage evidence-based PR acceptance policy](docs/pr-review-policy.md) before approving and merging. Contributor checks support, but do not replace, independent review.

The project prefers transparent, deterministic checks with evidence locations. AI suggestions must be explicitly optional and remain subject to human review. Never execute submitted code by default. No grader or LMS integration may bypass instructor approval.

See [starter issues](docs/starter-issues.md). For public security reports, use a synthetic reproduction only.
