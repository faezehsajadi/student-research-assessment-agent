# Starter issues for collaborators

Each issue should use a fictional fixture and specify verifiable acceptance criteria.

| Issue | Suggested label | Acceptance criteria |
|---|---|---|
| Add count-based validator for a second CSV metric | good first issue | Missing, invalid and matching values tested; no unsupported result claims |
| Improve DOCX heading extraction | good first issue | Heading styles and text can be distinguished with a generated toy DOCX |
| Add bibliography parser | enhancement | Parse synthetic BibTeX/RIS, report missing fields; never claim source validity |
| Add run-manifest duplicate test | good first issue | Different run IDs and duplicate case IDs are rejected or labelled for review |
| Improve dashboard keyboard navigation | accessibility | All inputs, filters and approval reachable without a mouse |
| Add PDF extraction regression fixture | help wanted | Synthetic page text can be located; damaged PDF is handled gracefully |
| Offline model advice robustness | help wanted | Invalid JSON, nonexistent evidence ID and fake quotes rejected; no automatic points |
| Design isolated reproduction adapter | discussion | Threat model and explicit approval boundary, restricted resources, no host secrets |

Maintainer policy: one issue per contribution, review the evidence and tests, then merge. No confidential data or university records.
