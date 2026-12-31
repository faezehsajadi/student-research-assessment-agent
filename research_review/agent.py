"""Orchestrated review pipeline with explicit provenance and human control."""
from collections import Counter
from pathlib import Path
from .validators import evaluate, Finding
from .rubric import load_rubric
from .intake import fingerprint

def _fingerprint(root, path):
    try:
        return fingerprint(root, path)
    except (OSError, ValueError):
        return None

def review(root: Path, rubric_path: Path, model=None):
    if not root.is_dir(): raise ValueError("Submission folder does not exist")
    r=load_rubric(rubric_path)
    criteria = r["criteria"]
    exports = {c["path"] for c in criteria if c["kind"] == "bibliography"}
    before = {path: _fingerprint(root, path) for path in exports}
    checks = [evaluate(root, c) for c in criteria]
    keys = ("path", "other_path", "claims_path")
    paths = sorted({c[k] for c in criteria for k in keys if k in c})
    after = {path: _fingerprint(root, path) for path in paths}
    changed = {path for path in exports if before[path] != after[path]}
    for c, finding in zip(criteria, checks):
        if any(c.get(k) in changed for k in keys):
            finding.status = "human_review"
            finding.suggested_points = None
            finding.detail = "The reference export changed during review. Reference authenticity is unverified."
            finding.next_step = "Review a stable copy of the export."
    files = [f for path, f in after.items() if f is not None and path not in changed]
    if model:
        try:
            from .ai_review import advisory_review
            checks.extend(advisory_review(root,r,model))
        except (ValueError,OSError,KeyError,TypeError,RuntimeError) as exc:
            checks.append(Finding("ai-0","Optional AI advice","human_review",[],
                                  f"Local AI review unavailable ({type(exc).__name__}). No advice inferred.",
                                  "Review manually or verify the local offline model.",0,None))
    return {"schema_version":"0.1","rubric":r.get("name","Research project"),"rubric_version":r.get("version","unknown"),
            "stage":"draft_requires_instructor_approval","model_advice":bool(model),
            "counts":dict(Counter(f.status for f in checks)),
            "max_points":sum(c["points"] for c in r["criteria"]),
            "suggested_points_subtotal":sum(f.suggested_points or 0 for f in checks),
            "suggested_max":sum(f.max_points for f in checks if f.suggested_points is not None),
            "findings":[f.as_dict() for f in checks],"file_fingerprints":files}
