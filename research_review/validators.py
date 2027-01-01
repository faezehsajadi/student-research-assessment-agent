"""Mechanical checks compare supplied evidence, not scientific truth."""
from dataclasses import dataclass, asdict
from pathlib import Path
import csv
import io
import json
import re
import zipfile
import xml.etree.ElementTree as ET
from .bibliography import check_bibliography
from .extractors import extract
from .intake import safe_file, read_json, read_text, InputError

@dataclass
class Finding:
    id: str
    criterion: str
    status: str
    evidence: list[str]
    detail: str
    next_step: str
    max_points: float
    suggested_points: float | None = None

    def as_dict(self):
        return asdict(self)

def evaluate(root: Path, c: dict) -> Finding:
    k = c["kind"]
    def result(status, evidence, detail, next_step):
        points = None
        if k != "bibliography" and c.get("auto_points") and status in {"confirmed", "missing", "inconsistent"}:
            points = c["points"] if status=="confirmed" else 0
        return Finding(c["id"], c["label"], status, evidence, detail, next_step, c["points"], points)
    path=c.get("path")
    if k=="manual":
        return result("human_review", [], "Scientific judgement is required. No automatic conclusion or grade.","Review the method and conclusions against the rubric.")
    try:
        if k=="bibliography":
            status, detail = check_bibliography(read_text(root, path), Path(path).suffix)
            return result(status, [path], detail + " Reference authenticity is unverified.",
                          "Inspect the export and verify the sources manually.")
        if k=="file":
            f=safe_file(root,path)
            if f.stat().st_size==0:
                return result("missing",[path],"File is empty.","Supply the nonempty required artifact.")
            return result("confirmed",[path],f"Required file is present ({f.stat().st_size} bytes). Contents not validated.","Review contents separately.")
        if k in {"field_equals","fields_match"}:
            a=read_json(root,path)
            key=c["key"]
            if key not in a:
                return result("missing",[path+":"+key],"Required field is absent.","Supply the field.")
            value=a[key]
            if k=="fields_match":
                other=c["other_path"]; other_key=c["other_key"]; b=read_json(root,other)
                if other_key not in b:
                    return result("missing",[other+":"+other_key],"Comparison field is absent.","Supply the comparison field.")
                expected=b[other_key]; sources=[path+":"+key,other+":"+other_key]
            else:
                expected=c["expected"]; sources=[path+":"+key,"instructor rubric:"+c["id"]]
            same=type(value)==type(expected) and value==expected
            return result("confirmed" if same else "inconsistent",sources,
                          "Values agree." if same else "Values differ between the declared field and its comparator.",
                          "Review underlying evidence." if same else "Reconcile the fields and document the correct version.")
        if k=="section":
            level = c.get("heading_level")
            spans = extract(root, path, heading_styles=level is not None)
            target=c["heading"].casefold().strip()
            if level is not None:
                matches = [s for s in spans if s.text.casefold() == target]
                for span in matches:
                    if span.heading_level == level:
                        return result("confirmed", [span.location],
                                      f"Section label has the Word Heading {level} paragraph style.",
                                      "Review layout, order and content manually.")
                return result("human_review", [s.location for s in matches[:5]] or [path],
                              f"Label found but Word Heading {level} style unverified." if matches
                              else "No matching styled paragraph was found.",
                              "Inspect the section label, style and layout in the original document.")
            for span in spans:
                if any(re.sub(r"^#{1,6}\s+","",line).strip().casefold()==target for line in span.text.splitlines()):
                    return result("confirmed",[span.location],"Expected section label found as an exact extracted line. Heading style, layout, quality and order are not verified.","Review template styling and content manually.")
            return result("human_review",[path],"Expected heading was not found in extracted text. Parsing or formatting may differ.","Inspect the original document.")
        if k=="metric":
            other=c["claims_path"]; key=c["claim_key"]; claims=read_json(root,other)
            if key not in claims or claims[key] is None:
                return result("missing",[other+":"+key],"Claim not supplied or not measured.","Supply measured result and corresponding evidence.")
            claimed=claims[key]
            if type(claimed)!=int or claimed<0:
                raise InputError("Metric claim must be a nonnegative integer")
            reader=csv.DictReader(io.StringIO(read_text(root,path)),strict=True)
            if not reader.fieldnames or len(set(reader.fieldnames))!=len(reader.fieldnames):
                raise InputError("CSV header missing or duplicated")
            rows=list(reader)
            if any(None in row or any(v is None for v in row.values()) for row in rows):
                raise InputError("CSV has inconsistent column counts")
            if not rows:
                return result("missing",[path],"Evidence file has no data rows.","Supply measured observation rows.")
            if "unique_key" in c:
                keycol=c["unique_key"]
                if keycol not in reader.fieldnames or any(not r[keycol].strip() for r in rows) or len({r[keycol] for r in rows})!=len(rows):
                    raise InputError("Missing or duplicate observation identifiers")
            if "run_key" in c:
                run=c["run_key"]
                if run not in claims or run not in reader.fieldnames or not isinstance(claims[run],str) or any(r[run]!=claims[run] for r in rows):
                    return result("inconsistent",[other+":"+run,path+":"+run],"Evidence run IDs do not match the claimed run.","Use saved outputs from the same documented run.")
            if k=="metric" and c["metric"]=="row_count":
                observed=len(rows)
            else:
                col=c["column"]
                if col not in reader.fieldnames: raise InputError("Required result column absent")
                if "allowed_values" in c and any(r[col] not in c["allowed_values"] for r in rows):
                    raise InputError("Unexpected values in measurement column")
                observed=sum(r[col]==c["value"] for r in rows)
            same=claimed==observed
            return result("confirmed" if same else "inconsistent",[other+":"+key,path+f":{len(rows)} data rows"],
                          f"Reported count: {claimed}; saved evidence count: {observed}. Counts do not prove the experiment was executed correctly.",
                          "Review experimental validity." if same else "Correct the claim or provide the matching saved run.")
        raise InputError("Unknown criterion")
    except FileNotFoundError:
        ev=[p for p in [path,c.get("claims_path"),c.get("other_path")] if p]
        return result("missing",ev,"Required input is absent.","Supply the missing file.")
    except (InputError,ValueError,KeyError,UnicodeError,OSError,csv.Error,zipfile.BadZipFile,ET.ParseError) as exc:
        return result("human_review",[path] if path else [],f"Validation could not complete: {type(exc).__name__}.","Inspect the format or provide a valid input; no result inferred.")
