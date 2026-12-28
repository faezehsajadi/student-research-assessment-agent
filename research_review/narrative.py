"""Precision-first manuscript count adapter (v0.2 development slice).

Only explicitly scoped English Results sentences of the form
"N of M test cases passed in RUN." (also "out of" or "/") are supported.
This is not general prose understanding, table extraction, or an LLM call.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path
import zipfile
import xml.etree.ElementTree as ET

from .extractors import WORD, _xml
from .intake import InputError, fingerprint, read_text, safe_file

SCHEMA = "narrative-count-1"
RUN = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}\Z")
CLAIM = re.compile(
    r"(?<![\w.])(?P<quote>(?P<passed>[0-9]{1,9})\s*(?:out of|of|/)\s*"
    r"(?P<tested>[0-9]{1,9})\s+test cases passed in "
    r"(?P<run>[A-Za-z0-9][A-Za-z0-9_-]{0,63})\.)(?=\s|$)",
    re.IGNORECASE,
)
QUALIFIER = re.compile(
    r"\b(?:target|planned|planning|expected|goal|hypothetical|would|could|"
    r"should|not|if|suppose|simulated example of|prior work|example statement)\b",
    re.IGNORECASE,
)
HEADING = re.compile(r"^ {0,3}#{1,6}\s+(.+?)\s*#*\s*$")
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")


@dataclass(frozen=True)
class EvidenceSpan:
    artifact: str
    artifact_sha256: str
    locator: str
    excerpt: str
    start_char: int
    end_char: int
    extractor_version: str = SCHEMA


@dataclass(frozen=True)
class CountClaim:
    claim_id: str
    metric: str
    passed: int
    tested: int
    unit: str
    run_id: str
    source: EvidenceSpan


@dataclass(frozen=True)
class EvidenceLink:
    claim_id: str
    run_id: str
    manifest_sha256: str
    structured_claim_sha256: str
    results_sha256: str
    manifest_locator: str
    structured_claim_locator: str
    results_locator: str


@dataclass(frozen=True)
class NarrativeResult:
    status: str
    evidence: list[str]
    detail: str
    next_step: str
    provenance: dict


def _result_spans(root: Path, path: str):
    """Yield plain paragraphs in the explicit Results section.

    Markdown code fences, block quotes, indented code, tables and list
    items are not claims. DOCX support requires a built-in Heading style
    and direct body paragraphs; tables and embedded objects are excluded.
    Character offsets are within the extracted source line/paragraph.
    """
    ext = Path(path).suffix.lower()
    active = False
    if ext == ".md":
        fence = None
        for i, line in enumerate(read_text(root, path).splitlines(), 1):
            marker = FENCE.match(line)
            if marker:
                token = marker.group(1)
                if fence is None:
                    fence = token
                elif token[0] == fence[0] and len(token) >= len(fence) and not line[marker.end():].strip():
                    fence = None
                continue
            if fence is not None:
                continue
            heading = HEADING.fullmatch(line)
            if heading:
                active = heading.group(1).strip().casefold() == "results"
                continue
            if active and line.strip() and not line.startswith(("    ", "\t")):
                stripped = line.lstrip(" ")
                if stripped.startswith((">", "|", "`", "<", '"', "'", "-", "*", "+")) or re.match(r"\d+[.)]\s", stripped):
                    continue
                yield f"{path}:line {i}", line
        return
    if ext == ".docx":
        with zipfile.ZipFile(safe_file(root, path)) as z:
            doc = _xml(z, "word/document.xml")
            body = doc.find(WORD + "body")
            if body is None:
                raise InputError("DOCX body absent")
            for i, para in enumerate(body.findall(WORD + "p"), 1):
                text = "".join(n.text or "" for n in para.iter(WORD + "t"))
                style = para.find(WORD + "pPr/" + WORD + "pStyle")
                name = style.get(WORD + "val", "") if style is not None else ""
                if re.fullmatch(r"Heading[1-9]", name, re.IGNORECASE):
                    active = text.strip().casefold() == "results"
                    continue
                if active and text.strip():
                    # Numbered paragraphs, hyperlinks, revision fields or
                    # embedded elements are outside this adapter's scope.
                    props = para.find(WORD + "pPr")
                    if props is not None and props.find(WORD + "numPr") is not None:
                        continue
                    if any(para.find(".//" + WORD + tag) is not None for tag in
                           ("ins", "del", "fldSimple", "instrText", "hyperlink", "drawing", "object")):
                        continue
                    if text.lstrip().startswith(('"', "'", ">", "`")):
                        continue
                    yield f"{path}:body paragraph {i}", text
        return
    raise InputError("Narrative adapter currently supports Markdown and DOCX")


def extract_claims(root: Path, path: str) -> tuple[list[CountClaim], bool]:
    before = fingerprint(root, path)
    found: list[CountClaim] = []
    ambiguous = False
    previous = ""
    for locator, text in _result_spans(root, path):
        # Track positive direct sentences only. If target/conditional language
        # appears in the same or immediately preceding span, abstain.
        for match in CLAIM.finditer(text):
            prefix = text[:match.start("quote")]
            if prefix.strip() and not re.search(r"[.!?]\s+$", prefix):
                ambiguous = True
                continue
            if QUALIFIER.search(text) or QUALIFIER.search(previous):
                ambiguous = True
                continue
            passed, tested = int(match["passed"]), int(match["tested"])
            if tested <= 0 or not 0 <= passed <= tested:
                ambiguous = True
                continue
            span = EvidenceSpan(path, before["sha256"], locator, match["quote"],
                                match.start("quote"), match.end("quote"))
            claim_id = hashlib.sha256(
                json.dumps(asdict(span), sort_keys=True, ensure_ascii=True).encode()
            ).hexdigest()
            found.append(CountClaim(claim_id, "test_case_pass_count", passed, tested,
                                    "test cases", match["run"], span))
        previous = text
    if fingerprint(root, path) != before:
        raise InputError("Manuscript changed during extraction")
    return found, ambiguous


def _strict_json(root: Path, path: str) -> dict:
    def pairs(items):
        obj = {}
        for key, val in items:
            if key in obj:
                raise InputError("Duplicate JSON key")
            obj[key] = val
        return obj
    obj = json.loads(read_text(root, path), object_pairs_hook=pairs)
    if not isinstance(obj, dict):
        raise InputError("Expected JSON object")
    return obj


def _result_rows(root: Path, path: str) -> list[dict]:
    reader = csv.DictReader(io.StringIO(read_text(root, path)), strict=True)
    required = {"case_id", "run_id", "passed"}
    if not reader.fieldnames or not required.issubset(reader.fieldnames) or len(set(reader.fieldnames)) != len(reader.fieldnames):
        raise InputError("CSV needs unique case_id, run_id, passed columns")
    rows = list(reader)
    if any(None in row or any(v is None for v in row.values()) for row in rows):
        raise InputError("Malformed CSV rows")
    if any(not row["case_id"].strip() or row["case_id"] != row["case_id"].strip() for row in rows):
        raise InputError("Blank or noncanonical case identifier")
    if len({row["case_id"] for row in rows}) != len(rows):
        raise InputError("Duplicate case identifier")
    if any(row["passed"] not in {"true", "false"} for row in rows):
        raise InputError("Unsupported passed values")
    return rows


def verify_count(root: Path, config: dict) -> NarrativeResult:
    """Three-way comparison; numeric comparison only after unique run binding."""
    paper, structured, results, manifest = (
        config["manuscript_path"], config["claims_path"], config["path"], config["manifest_path"]
    )
    evidence = [paper, manifest + ":run_id", structured + ":tested,passed,run_id", results]
    provenance = {"schema_version": SCHEMA, "claims": [], "binding": None, "counts": None,
                  "extractor": "deterministic_english_results_sentence"}
    def done(status, detail, action):
        return NarrativeResult(status, evidence, detail, action, provenance)

    try:
        found, ambiguous = extract_claims(root, paper)
        provenance["claims"] = [asdict(c) for c in found]
        if not found or ambiguous or len(found) != 1:
            return done("human_review",
                        "No unique, unqualified, supported count sentence in the Results section; no conclusion inferred.",
                        "Inspect the manuscript and specify an unambiguous count and run; unsupported prose needs human review.")
        claim = found[0]
        evidence[0] = claim.source.locator
        snapshots = {p: fingerprint(root, p) for p in dict.fromkeys((paper, manifest, structured, results))}
        if snapshots[paper]["sha256"] != claim.source.artifact_sha256:
            raise InputError("Manuscript changed between extraction and binding")
        m = _strict_json(root, manifest)
        j = _strict_json(root, structured)
        if any(j.get(k) is None for k in ("tested", "passed")) or m.get("run_id") is None or j.get("run_id") is None:
            return done("missing", "Required structured count or run ID is absent or not measured.",
                        "Supply the complete matched-run manifest and measured structured counts.")
        if (type(j["tested"]) is not int or type(j["passed"]) is not int
                or not 0 <= j["passed"] <= j["tested"] or j["tested"] <= 0):
            raise InputError("Structured counts must be valid nonnegative integers")
        if any(not isinstance(run, str) or not RUN.fullmatch(run) for run in (m["run_id"], j["run_id"])):
            raise InputError("Invalid run identifier")
        rows = _result_rows(root, results)
        if not rows:
            return done("missing", "Saved evidence contains no observations.", "Supply saved observations for the declared run.")
        if claim.run_id != m["run_id"] or claim.run_id != j["run_id"] or any(r["run_id"] != claim.run_id for r in rows):
            return done("human_review", "Manuscript, manifest, structured claims and CSV do not identify the same unique run. Numeric comparison withheld.",
                        "Identify and supply matching evidence from exactly one run.")
        if any(fingerprint(root, p) != old for p, old in snapshots.items()):
            raise InputError("Evidence changed during assessment")
        link = EvidenceLink(claim.claim_id, claim.run_id, snapshots[manifest]["sha256"],
                            snapshots[structured]["sha256"], snapshots[results]["sha256"],
                            manifest + ":run_id", structured + ":tested,passed,run_id",
                            results + f":{len(rows)} data rows; case_id,run_id,passed")
        evidence[-1] = link.results_locator
        observed = {"tested": len(rows), "passed": sum(r["passed"] == "true" for r in rows)}
        declared = {"tested": j["tested"], "passed": j["passed"]}
        paper_counts = {"tested": claim.tested, "passed": claim.passed}
        provenance["binding"] = asdict(link)
        provenance["counts"] = {"manuscript": paper_counts, "structured": declared, "observed": observed}
        same = paper_counts == declared == observed
        detail = (f'Manuscript: {claim.passed}/{claim.tested}; structured JSON: {declared["passed"]}/{declared["tested"]}; '
                  f'saved CSV: {observed["passed"]}/{observed["tested"]}. Run: {claim.run_id}. '
                  "Scoped count comparison only; not scientific validity or log authenticity.")
        return done("confirmed" if same else "inconsistent", detail,
                    "Review scientific validity manually." if same else "Correct the conflicting count or provide matching evidence; instructor decides.")
    except FileNotFoundError:
        return done("missing", "A required artifact is missing.", "Supply the manuscript, manifest, structured claims and saved CSV.")
    except (InputError, ValueError, UnicodeError, OSError, KeyError, TypeError,
            csv.Error, zipfile.BadZipFile, ET.ParseError) as exc:
        return done("human_review", f"Count comparison could not complete: {type(exc).__name__}. No number inferred.",
                    "Inspect the source format, identifiers, counts and stable revision.")
