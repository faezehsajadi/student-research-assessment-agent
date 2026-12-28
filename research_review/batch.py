"""Local, incremental cohort assessment. No mail, model calls or code execution."""
from __future__ import annotations
import argparse
from collections import Counter
import hashlib
from html import escape
import json
from pathlib import Path, PurePosixPath
import re
import sys
from . import __version__
from .intake import fingerprint, InputError
from .rubric import load_rubric
from .validators import evaluate
from .reporting import save_reports

def digest(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True,ensure_ascii=False,separators=(",",":")).encode()).hexdigest()

def engine_id():
    # Invalidate cached conclusions after a validator/extractor/report implementation change.
    here=Path(__file__).resolve().parent
    return digest({"version":__version__,"python":sys.version,
                   "implementation":{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(here.glob("*.py"))}})

def safe_dir(base: Path, relative: str) -> Path:
    if not isinstance(relative,str) or not relative or "\\" in relative or ":" in relative:
        raise InputError("Expected portable relative submission folder")
    rel=PurePosixPath(relative)
    if rel.is_absolute() or ".." in rel.parts or not rel.parts:
        raise InputError("Unsafe submission path")
    base=base.resolve(strict=True); cur=base
    for part in rel.parts:
        cur=cur/part
        if cur.is_symlink(): raise InputError("Symlink submissions are not accepted")
    if not cur.is_dir() or not cur.resolve().is_relative_to(base):
        raise InputError("Submission directory is missing or unsafe")
    return cur

def snapshot(root, rubric):
    paths={c[k] for c in rubric["criteria"] for k in ("path","other_path","claims_path","manuscript_path","manifest_path") if k in c}
    paths.update(p for p in rubric.get("ai_documents",[]) if isinstance(p,str))
    out={}
    for p in sorted(paths):
        try: out[p]=fingerprint(root,p)
        except FileNotFoundError: out[p]={"file":p,"state":"missing"}
        except (OSError,ValueError): out[p]={"file":p,"state":"unreadable"}
    return out

def load_cache(path):
    try:
        if path.is_symlink() or path.stat().st_size>5*1024*1024:return {}
        obj=json.loads(path.read_text(encoding="utf-8"))
        return obj if isinstance(obj,dict) else {}
    except (OSError,ValueError): return {}

def atomic_json(path,obj):
    temp=path.with_suffix(".tmp")
    if temp.is_symlink(): raise InputError("Unsafe cache path")
    temp.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    temp.replace(path)

def valid_cached(f,c):
    return isinstance(f,dict) and f.get("id")==c["id"] and f.get("criterion")==c["label"] and f.get("status") in {"confirmed","inconsistent","missing","human_review"} and f.get("max_points")==c["points"] and all(k in f for k in ("detail","evidence","next_step","suggested_points")) and (c["kind"] != "narrative_count" or isinstance(f.get("provenance"),dict))

def assess_one(root, rubric, target, implementation):
    # Cache scoped to a single pseudonymous submission, never shared across students.
    target.mkdir(parents=True,exist_ok=True)
    if target.is_symlink():raise InputError("Unsafe output path")
    prior=load_cache(target/"cache.json")
    before=snapshot(root,rubric)
    rubric_hash=digest(rubric)
    revision=digest({"rubric":rubric_hash,"engine":implementation,"inputs":before})
    version_dir=target/("rev-"+revision[:20])
    previous=prior.get("criteria",{}) if prior.get("engine_id")==implementation else {}
    if not isinstance(previous,dict):previous={}
    if prior.get("revision")==revision and (version_dir/"review.html").is_file() and (version_dir/"review.json").is_file() and all(x.get("state")!="unreadable" for x in before.values()):
        report=load_cache(version_dir/"review.json")
        existing=report.get("findings")
        if isinstance(existing,list) and len(existing)==len(rubric["criteria"]) and all(valid_cached(f,c) for f,c in zip(existing,rubric["criteria"])):
            return {"revision":revision,"mode":"unchanged","rechecked":0,"reused":len(existing),"counts":report["counts"],"report":version_dir.name+"/review.html"}
    updated={}; findings=[]; rechecked=reused=0
    # The complete rubric hash is in the key, so grade-policy changes force re-evaluation.
    for c in rubric["criteria"]:
        deps={c[k]:before[c[k]] for k in ("path","other_path","claims_path","manuscript_path","manifest_path") if k in c}
        if c["kind"]=="manual":
            # Manual findings always remain unresolved; never reuse final scores or approval.
            deps=before
        key=digest({"criterion":c,"rubric":rubric_hash,"engine":implementation,"files":deps})
        old=previous.get(c["id"],{})
        if isinstance(old,dict) and old.get("key")==key and valid_cached(old.get("finding"),c) and all(x.get("state")!="unreadable" for x in deps.values()):
            f=old["finding"]; reused+=1
        else:
            f=evaluate(root,c).as_dict(); rechecked+=1
        updated[c["id"]]={"key":key,"finding":f};findings.append(f)
    if snapshot(root,rubric)!=before:
        raise InputError("Submission changed during assessment; retry the stable revision")
    report={"schema_version":"0.1","rubric":rubric.get("name","Research project"),"rubric_version":rubric.get("version","unknown"),
            "stage":"draft_requires_instructor_approval","model_advice":False,
            "counts":dict(Counter(f["status"] for f in findings)),
            "max_points":sum(c["points"] for c in rubric["criteria"]),
            "suggested_points_subtotal":sum(f["suggested_points"] or 0 for f in findings),
            "suggested_max":sum(f["max_points"] for f in findings if f["suggested_points"] is not None),
            "findings":findings,"file_fingerprints":[v for v in before.values() if "sha256" in v],
            "revision":revision,"rechecked":rechecked,"reused":reused,
            "previous_revision":prior.get("revision")}
    if version_dir.is_symlink():raise InputError("Unsafe revision directory")
    # Immutable reports by content version. Reprocessing a previous version replaces only
    # its draft machine findings; approved results are separate and never loaded.
    save_reports(report,version_dir)
    atomic_json(target/"cache.json",{"engine_id":implementation,"revision":revision,"criteria":updated})
    return {"revision":revision,"mode":"reviewed" if not prior else "updated","rechecked":rechecked,"reused":reused,"counts":report["counts"],"report":version_dir.name+"/review.html"}

def batch_review(manifest: Path, rubric_path: Path, output: Path):
    manifest=manifest.resolve(strict=True)
    doc=json.loads(manifest.read_text(encoding="utf-8"))
    records=doc.get("submissions") if isinstance(doc,dict) else None
    if not isinstance(records,list) or not 1<=len(records)<=500:raise InputError("Manifest needs 1–500 submissions")
    default=load_rubric(rubric_path)
    ids=[item.get("id") if isinstance(item,dict) else None for item in records]
    if any(not isinstance(k,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}",k) for k in ids) or len(set(ids))!=len(ids):
        raise InputError("Use unique, pseudonymous, portable submission IDs")
    output=output.resolve()
    if output.is_relative_to(manifest.parent):
        raise InputError("Use a private output folder outside the cohort manifest folder")
    output.mkdir(parents=True,exist_ok=True)
    implementation=engine_id()
    rows=[]
    for item in records:
        ident=item["id"]
        try:
            root=safe_dir(manifest.parent,item["path"])
            rubric=default
            if "rubric" in item:
                # Optional instructor-provided per-submission rubric in manifest folder, not student folder.
                rel=PurePosixPath(item["rubric"])
                if rel.is_absolute() or ".." in rel.parts:
                    raise InputError("Unsafe per-submission rubric path")
                candidate=manifest.parent.joinpath(*rel.parts)
                if not candidate.resolve().is_relative_to(manifest.parent) or candidate.is_symlink() or candidate.resolve().is_relative_to(root):
                    raise InputError("Per-submission rubric must be private instructor configuration outside student folder")
                rubric=load_rubric(candidate)
            result=assess_one(root,rubric,output/ident,implementation)
            result["id"]=ident;result["report"]=ident+"/"+result["report"];rows.append(result)
        except (InputError,ValueError,OSError,KeyError,TypeError) as exc:
            rows.append({"id":ident,"mode":"error","detail":type(exc).__name__+": check the configured input or stable version","rechecked":0,"reused":0,"counts":{},"report":None})
    summary={"schema_version":"batch-0.1","stage":"draft_only","submissions":rows,
             "total_rechecked":sum(x["rechecked"] for x in rows),"total_reused":sum(x["reused"] for x in rows)}
    atomic_json(output/"cohort.json",summary)
    (output/"index.html").write_text(index_html(summary),encoding="utf-8")
    return summary

def index_html(summary):
    rows=[]
    for r in summary["submissions"]:
        c=r["counts"];link=f'<a href="{escape(r["report"],quote=True)}">Open draft report</a>' if r["report"] else "Check the input"
        rows.append(f'<tr><td><b>{escape(r["id"])}</b></td><td>{escape(r["mode"])}</td><td>{c.get("confirmed",0)}</td><td>{c.get("inconsistent",0)}</td><td>{c.get("missing",0)}</td><td>{c.get("human_review",0)}</td><td>{r["rechecked"]}</td><td>{r["reused"]}</td><td>{link}</td></tr>')
    return '<!doctype html><html lang="en"><meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'; base-uri \'none\'"><title>Student Research Assessment Agent | Cohort</title><style>body{margin:0;background:#f4f7fa;color:#183249;font:16px system-ui}header{background:#183249;color:white;padding:30px 5%}main{max-width:1200px;margin:25px auto;padding:0 20px}.cards{display:flex;gap:16px;flex-wrap:wrap}.card{background:white;padding:20px;border-radius:12px;border:1px solid #d8e3ec;flex:1}strong{font-size:28px;display:block}table{width:100%;border-collapse:collapse;background:white;margin:24px 0}th,td{padding:14px;border:1px solid #d8e3ec;text-align:left}th{background:#e7eef3}a{color:#176d78}p{line-height:1.5}</style><header><h1>Student Research Assessment Agent</h1><p>Local cohort review · Draft evidence · Instructor approval required</p></header><main><div class="cards"><div class="card">Submissions<strong>'+str(len(rows))+'</strong></div><div class="card">Checks re-evaluated<strong>'+str(summary["total_rechecked"])+'</strong></div><div class="card">Unchanged checks reused<strong>'+str(summary["total_reused"])+'</strong></div></div><p>Unchanged evidence is not re-evaluated. Alerts and human-review requirements remain visible. All reports are drafts; this index never submits grades or contacts students.</p><table><thead><tr><th>ID</th><th>Revision status</th><th>Confirmed</th><th>Conflict</th><th>Missing</th><th>Human review</th><th>Rechecked</th><th>Reused</th><th>Report</th></tr></thead><tbody>'+''.join(rows)+'</tbody></table></main></html>'

def main():
    parser=argparse.ArgumentParser(description="Batch review a private cohort without email or repeating unchanged checks.")
    parser.add_argument("--manifest",type=Path,required=True)
    parser.add_argument("--rubric",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    try:summary=batch_review(args.manifest,args.rubric,args.output)
    except (ValueError,OSError) as exc:parser.error(str(exc))
    print(f"Rechecked: {summary['total_rechecked']}; reused: {summary['total_reused']}. Draft cohort index: {args.output/'index.html'}")
    return 0 if all(x["mode"]!="error" for x in summary["submissions"]) else 1
if __name__=="__main__":raise SystemExit(main())
