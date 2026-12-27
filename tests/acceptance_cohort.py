"""Synthetic end-to-end acceptance scenario; invokes the public CLI, not internals.

Run from the repository root:
    python tests/acceptance_cohort.py --output /tmp/assessment-acceptance
Only fictional data are generated. A distinct negative-control submission tests
the known boundary: narrative claims in a paper are not parsed into JSON metrics.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
SCENARIOS={
    "S01":("Complete synthetic submission",{}),
    "S02":("Inflated passing-count claim",{"passed":"inconsistent"}),
    "S03":("Reference export missing",{"refs":"missing"}),
    "S04":("Saved output from a different run",{"tested":"inconsistent","passed":"inconsistent"}),
    "S05":("Duplicate case ID",{"tested":"human_review","passed":"human_review"}),
    "S06":("Source code absent",{"code":"missing"}),
    "S07":("Malformed result row",{"tested":"human_review","passed":"human_review"}),
    "S08":("Wrong project title",{"scope":"inconsistent"}),
    "S09":("Passing-count claim not measured",{"passed":"missing"}),
    "S10":("Required heading not extracted",{"methods":"human_review"}),
    "S11":("Wrong number of test cases",{"tested":"inconsistent"}),
    "S12":("Empty paper",{"paper":"missing","methods":"human_review"}),
    "S13":("Negative control: contradictory narrative not represented in JSON",{}),
}
COMMON={"scope":"confirmed","paper":"confirmed","methods":"confirmed","slides":"confirmed","code":"confirmed","run":"confirmed","tested":"confirmed","passed":"confirmed","refs":"confirmed","method_quality":"human_review","interpretation":"human_review"}

def modify_json(path, **updates):
    obj=json.loads(path.read_text());obj.update(updates);path.write_text(json.dumps(obj,indent=2)+"\n")

def fixtures(root):
    for sid in SCENARIOS:
        case=root/sid
        shutil.copytree(ROOT/"examples/complete",case,ignore=shutil.ignore_patterns("__pycache__"))
        if sid=="S01":
            (case/"experiment.py").write_text("from pathlib import Path\nPath(__file__).with_name(\"executed.marker\").write_text(\"fixture was executed\")\n")
        elif sid=="S02":
            modify_json(case/"claims.json",passed=20)
            paper=case/"paper.md";paper.write_text(paper.read_text().replace("18 of 20","20 of 20"))
        elif sid=="S03":(case/"references.bib").unlink()
        elif sid=="S04":
            p=case/"results.csv";p.write_text(p.read_text().replace("synthetic-run-01","synthetic-run-02"))
        elif sid=="S05":
            p=case/"results.csv";p.write_text(p.read_text()+p.read_text().splitlines()[1]+"\n")
        elif sid=="S06":(case/"experiment.py").unlink()
        elif sid=="S07":
            p=case/"results.csv";p.write_text(p.read_text()+"case-21,synthetic-run-01\n")
        elif sid=="S08":modify_json(case/"submission.json",title="Unrelated synthetic project")
        elif sid=="S09":modify_json(case/"claims.json",passed=None)
        elif sid=="S10":
            p=case/"paper.md";p.write_text(p.read_text().replace("## Methods","## Procedure"))
        elif sid=="S11":modify_json(case/"claims.json",tested=19)
        elif sid=="S12":(case/"paper.md").write_text("")
        elif sid=="S13":
            p=case/"paper.md";p.write_text(p.read_text().replace("18 of 20","20 of 20"))
    (root/"cohort.json").write_text(json.dumps({"submissions":[{"id":s,"path":s} for s in SCENARIOS]},indent=2))

def run_cli(root,out,rubric):
    cmd=[sys.executable,"-m","research_review.batch","--manifest",str(root/"cohort.json"),"--rubric",str(rubric),"--output",str(out)]
    run=subprocess.run(cmd,cwd=ROOT,check=True,capture_output=True,text=True)
    print(run.stdout.strip())
    summary=json.loads((out/"cohort.json").read_text())
    reports={}
    for row in summary["submissions"]:
        report=out/row["report"]
        reports[row["id"]]=json.loads(report.with_name("review.json").read_text())
    return summary,reports

def score(reports,expected_overrides):
    results=[];matrix=Counter()
    for sid,(description,default_overrides) in SCENARIOS.items():
        want={**COMMON,**expected_overrides.get(sid,default_overrides)}
        got={f["id"]:f["status"] for f in reports[sid]["findings"]}
        for key,value in want.items():
            observed=got.get(key,"absent")
            matrix[(value,observed)]+=1
            results.append({"submission":sid,"scenario":description,"criterion":key,"expected":value,"observed":observed,"match":observed==value})
    return results,matrix

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--output",type=Path,required=True)
    args=p.parse_args()
    out=args.output.resolve()
    out.mkdir(parents=True,exist_ok=True)
    if any(out.iterdir()):raise SystemExit("Choose an empty output directory for a clean acceptance run")
    with tempfile.TemporaryDirectory() as d:
        root=Path(d)/"cohort";root.mkdir()
        fixtures(root)
        rubric=ROOT/"rubrics/generic_research_project.json"
        first,first_reports=run_cli(root,out/"private-reports",rubric)
        results,matrix=score(first_reports,{})
        # A second identical submission cycle must not re-evaluate unchanged criteria.
        second,second_reports=run_cli(root,out/"private-reports",rubric)
        # Three students revise only the identified evidence.
        modify_json(root/"S02/claims.json",passed=18)
        paper=root/"S02/paper.md";paper.write_text(paper.read_text().replace("20 of 20","18 of 20"))
        shutil.copy(root/"S01/references.bib",root/"S03/references.bib")
        p=root/"S04/results.csv";p.write_text(p.read_text().replace("synthetic-run-02","synthetic-run-01"))
        third,third_reports=run_cli(root,out/"private-reports",rubric)
        revised,revised_matrix=score(third_reports,{"S02":{},"S03":{},"S04":{}})
        # An instructor rubric version change must invalidate all cached criteria.
        r=json.loads(rubric.read_text());r["version"]="acceptance-revised"
        revised_rubric=Path(d)/"rubric-v2.json";revised_rubric.write_text(json.dumps(r))
        fourth,_=run_cli(root,out/"private-reports",revised_rubric)
        sentinel_executed=(root/"S01/executed.marker").exists()
        narrative_conflict_detected=any(f["status"]=="inconsistent" and any("paper.md" in loc for loc in f["evidence"]) for f in first_reports["S13"]["findings"])

    result={
        "cases":len(SCENARIOS),"criteria_per_submission":len(COMMON),"fixture_comparisons":len(results),
        "first_pass_matches":sum(x["match"] for x in results),
        "mechanical_false_confirmations":sum(x["observed"]=="confirmed" and x["expected"]!="confirmed" for x in results),
        "revised_matches":sum(x["match"] for x in revised),
        "first":{"rechecked":first["total_rechecked"],"reused":first["total_reused"]},
        "unchanged":{"rechecked":second["total_rechecked"],"reused":second["total_reused"]},
        "partial_revision":{"rechecked":third["total_rechecked"],"reused":third["total_reused"]},
        "rubric_change":{"rechecked":fourth["total_rechecked"],"reused":fourth["total_reused"]},
        "first_status_counts":dict(Counter(x["observed"] for x in results)),
        "negative_control":{"id":"S13","description":"Narrative paper says 20/20, structured claims and log agree on 18/20.","metric_status":next(x["observed"] for x in results if x["submission"]=="S13" and x["criterion"]=="passed"),"narrative_conflict_detected":narrative_conflict_detected,"limitation":"The current structured count validator does not extract and reconcile claims from manuscript narrative. A confirmed check is scoped only to the configured JSON/CSV pair."},
        "cases_detail":results,"revised_detail":revised,
        "moodle_live_tested":False,"live_model_tested":False,"sentinel_executed":sentinel_executed,
    }
    (out/"acceptance-results.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps({k:v for k,v in result.items() if k not in ("cases_detail","revised_detail")},indent=2))
    assert result["first_pass_matches"]==result["fixture_comparisons"],"Configured fixture states differ"
    assert result["revised_matches"]==result["fixture_comparisons"],"Revised fixture states differ"
    assert result["unchanged"]["rechecked"]==0 and result["unchanged"]["reused"]==result["fixture_comparisons"]
    assert 0<result["partial_revision"]["rechecked"]<result["fixture_comparisons"]
    assert result["rubric_change"]["rechecked"]==result["fixture_comparisons"]
    assert not sentinel_executed,"Submission sentinel was executed"
    print("PASS: scoped acceptance and incremental review assertions; negative-control limitation documented.")

if __name__=="__main__":main()
