"""Instructor-controlled, versioned criteria; no evaluation code in config."""
import json
import math
from pathlib import Path
from .intake import InputError, MAX_TEXT

KINDS = {"file", "field_equals", "fields_match", "section", "metric", "manual", "narrative_count"}
def load_rubric(path: Path) -> dict:
    if path.stat().st_size > MAX_TEXT:
        raise InputError("Rubric too large")
    r = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(r, dict) or type(r.get("criteria")) is not list or not r["criteria"]:
        raise InputError("Rubric requires a non-empty criteria list")
    seen = set()
    for c in r["criteria"]:
        if not isinstance(c, dict) or not all(isinstance(c.get(k), str) and c[k].strip() for k in ("id","label","kind")):
            raise InputError("Each criterion needs id, label and kind")
        if not c["id"].isascii() or not c["id"].replace("_","").replace("-","").isalnum():
            raise InputError("Criterion IDs must use ASCII letters, numbers, underscore or hyphen")
        if c["id"] in seen or c["kind"] not in KINDS:
            raise InputError("Duplicate criterion ID or unsupported check")
        seen.add(c["id"])
        points = c.get("points")
        if type(points) not in (float,int) or not math.isfinite(points) or points < 0:
            raise InputError("Criterion requires nonnegative finite points")
        if c.get("auto_points",False) is not False and c.get("auto_points") is not True:
            raise InputError("auto_points must be boolean")
        if c["kind"] in {"manual", "narrative_count"} and c.get("auto_points"):
            raise InputError("Manual and narrative-pilot checks may not receive automatic points")
        required = {"file":("path",), "field_equals":("path","key","expected"),
                    "fields_match":("path","key","other_path","other_key"),
                    "section":("path","heading"), "metric":("path","claims_path","claim_key","metric"),
                    "narrative_count":("path","claims_path","manuscript_path","manifest_path"),
                    "manual":()}[c["kind"]]
        if any(k not in c for k in required):
            raise InputError(f"Criterion {c['id']} missing configuration")
        for k in required:
            if k!="expected" and (not isinstance(c[k],str) or not c[k]):
                raise InputError(f"Criterion {c['id']} has invalid {k}")
        if c["kind"]=="narrative_count":
            if c["points"] != 0:
                raise InputError("Narrative pilot findings are advisory and must have zero points")
            if len({c[k] for k in required}) != len(required):
                raise InputError("Narrative count requires four distinct artifacts")
            if Path(c["manuscript_path"]).suffix.lower() not in {".md", ".docx"}:
                raise InputError("Narrative count supports Markdown or DOCX")
        if c["kind"]=="metric":
            if c["metric"] not in {"row_count","count_equals"}:
                raise InputError("Unsupported metric")
            if c["metric"]=="count_equals" and (not isinstance(c.get("column"),str) or not isinstance(c.get("value"),str)):
                raise InputError("count_equals requires column and value strings")
            if "allowed_values" in c and (not isinstance(c["allowed_values"],list) or not all(isinstance(v,str) for v in c["allowed_values"])):
                raise InputError("allowed_values must be a list of strings")
    if len(seen)>100:
        raise InputError("Rubric limited to 100 criteria")
    return r
