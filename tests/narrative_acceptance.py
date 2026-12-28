"""Fixed, hand-labelled synthetic CLI acceptance suite for narrative-count-1.

This evaluates a deliberately narrow deterministic rule, not an LLM or
general scientific claim extraction. All annotations are specified before
each run; the suite does not estimate real-world precision or recall.
"""
from collections import Counter
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from test_narrative import copy_case, set_results, docx
RUBRIC=ROOT/"rubrics/narrative_count_pilot.json"
RUN="synthetic-run-01"
VALID=f"18 of 20 test cases passed in {RUN}."
CASE_S13=f"20 of 20 test cases passed in {RUN}."
def claim(passed,tested,quote,run=RUN):
    return (passed,tested,run,quote)

# Fixed annotations and expected status; multiple positive claims are extracted
# but must not be resolved to one count by the verifier.
SCENARIOS=[
    ("N01","Existing example",None,"none","confirmed",[claim(18,20,VALID)]),
    ("S13","Prose disagrees with consistent JSON and log",CASE_S13,"none","inconsistent",[claim(20,20,CASE_S13)]),
    ("N03","Slash notation",f"18/20 test cases passed in {RUN}.","none","confirmed",[claim(18,20,f"18/20 test cases passed in {RUN}.")]),
    ("N04","Out-of notation with whitespace",f" 18 out of 20 test cases passed in {RUN}.","none","confirmed",[claim(18,20,f"18 out of 20 test cases passed in {RUN}.")]),
    ("N05","Paper identifies a different run","18 of 20 test cases passed in other-run.","none","human_review",[claim(18,20,"18 of 20 test cases passed in other-run.","other-run")]),
    ("N06","Structured denominator differs",VALID,"json_denominator","inconsistent",[claim(18,20,VALID)]),
    ("N07","Paper numerator is smaller",f"17 of 20 test cases passed in {RUN}.","none","inconsistent",[claim(17,20,f"17 of 20 test cases passed in {RUN}.")]),
    ("N08","Quoted Markdown, not a direct claim","> "+VALID,"none","human_review",[]),
    ("N09","No stated run","18 of 20 test cases passed.","none","human_review",[]),
    ("N10","Unsupported F1 metric","Random Forest F1 was 0.95.","none","human_review",[]),
    ("N11","Target language in preceding paragraph","The following is a target:\n"+VALID,"none","human_review",[]),
    ("N12","Fenced text, not a direct claim","```text\n"+VALID+"\n```","none","human_review",[]),
    ("N13","Multiple candidate counts",VALID+" "+CASE_S13,"none","human_review",[claim(18,20,VALID),claim(20,20,CASE_S13)]),
    ("N14","Ancillary references missing",VALID,"refs_missing","confirmed",[claim(18,20,VALID)]),
    ("N15","Evidence file absent",VALID,"csv_missing","missing",[claim(18,20,VALID)]),
    ("N16","Duplicate observation row",VALID,"duplicate_row","human_review",[claim(18,20,VALID)]),
    ("N17","Wrong evidence run",VALID,"csv_run","human_review",[claim(18,20,VALID)]),
    ("N18","Impossible reported count",f"21 of 20 test cases passed in {RUN}.","none","human_review",[]),
    ("N19","Claim only in Discussion",VALID,"discussion","human_review",[]),
    ("N20","DOCX styled Results body paragraph",VALID,"docx","confirmed",[claim(18,20,VALID)]),
    ("N21","Structured count not measured",VALID,"json_null","missing",[claim(18,20,VALID)]),
    ("N22","Duplicate JSON count key",VALID,"json_duplicate","human_review",[claim(18,20,VALID)]),
    ("N23","Mixed CSV runs",VALID,"csv_mixed","human_review",[claim(18,20,VALID)]),
    ("N24","Manuscript sentence is negated",VALID+" This is not an observed result.","none","human_review",[]),
    ("N25","JSON/CSV both agree but paper denominator differs",f"18 of 21 test cases passed in {RUN}.","none","inconsistent",[claim(18,21,f"18 of 21 test cases passed in {RUN}.")])
]

def make_case(root, ident, line, variant):
    sub=root/ident;sub.mkdir()
    case=copy_case(sub)
    rubric=RUBRIC
    if line is not None:set_results(case,line)
    if variant.startswith("json_"):
        p=case/"claims.json"
        obj=json.loads(p.read_text())
        if variant=="json_denominator":obj["tested"]=19
        elif variant=="json_null":obj["passed"]=None
        elif variant=="json_duplicate":
            p.write_text('{"run_id":"synthetic-run-01","tested":20,"passed":20,"passed":18}')
            return case,rubric
        p.write_text(json.dumps(obj))
    elif variant=="refs_missing":(case/"references.bib").unlink()
    elif variant=="csv_missing":(case/"results.csv").unlink()
    elif variant=="duplicate_row":
        p=case/"results.csv";data=p.read_text();p.write_text(data+data.splitlines()[1]+"\n")
    elif variant=="csv_run":
        p=case/"results.csv";p.write_text(p.read_text().replace(RUN,"other-run"))
    elif variant=="csv_mixed":
        p=case/"results.csv";p.write_text(p.read_text().replace(RUN,"other-run",1))
    elif variant=="discussion":
        p=case/"paper.md";p.write_text(p.read_text().replace("## Results","## Discussion"))
    elif variant=="docx":
        docx(case,line)
        data=json.loads(RUBRIC.read_text())
        data["criteria"][-1]["manuscript_path"]="paper.docx"
        rubric=sub/"docx-rubric.json";rubric.write_text(json.dumps(data))
    return case,rubric

def main():
    ap=argparse.ArgumentParser();ap.add_argument("--output",type=Path,required=True);args=ap.parse_args()
    out=args.output.resolve();out.mkdir(parents=True,exist_ok=True)
    if any(out.iterdir()):raise SystemExit("Output directory must be empty")
    records=[]
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        for ident,description,line,variant,want_status,want_claims in SCENARIOS:
            case,rubric=make_case(root,ident,line,variant)
            target=out/ident
            subprocess.run([sys.executable,"-m","research_review","--submission",str(case),
                            "--rubric",str(rubric),"--output",str(target)],cwd=ROOT,check=True,capture_output=True)
            report=json.loads((target/"review.json").read_text())
            f=next(f for f in report["findings"] if f["id"]=="narrative_pass_count")
            extracted=f["provenance"]["claims"]
            actual=[]
            for c in extracted:
                source=c["source"];artifact=case/source["artifact"]
                assert hashlib.sha256(artifact.read_bytes()).hexdigest()==source["artifact_sha256"]
                if artifact.suffix==".md":
                    loc=int(source["locator"].rsplit(" ",1)[1]);span=artifact.read_text().splitlines()[loc-1]
                    assert span[source["start_char"]:source["end_char"]]==source["excerpt"]
                else:
                    assert source["locator"]=="paper.docx:body paragraph 2"
                    assert line[source["start_char"]:source["end_char"]]==source["excerpt"]
                actual.append(claim(c["passed"],c["tested"],source["excerpt"],c["run_id"]))
            matched=sum((Counter(want_claims)&Counter(actual)).values())
            record={"id":ident,"description":description,"expected_status":want_status,"observed_status":f["status"],
                    "expected_claims":want_claims,"observed_claims":actual,"matched_claims":matched,
                    "binding_present":f["provenance"]["binding"] is not None,"counts":f["provenance"]["counts"]}
            records.append(record)
            assert f["status"]==want_status,record
            assert Counter(want_claims)==Counter(actual),record
            assert f["suggested_points"] is None and report["max_points"]==100
            if want_status=="human_review": assert f["provenance"]["counts"] is None
            if ident=="S13":
                assert f["provenance"]["counts"]=={"manuscript":{"tested":20,"passed":20},
                    "structured":{"tested":20,"passed":18},"observed":{"tested":20,"passed":18}}
    expected=sum(len(x["expected_claims"]) for x in records)
    extracted=sum(len(x["observed_claims"]) for x in records)
    matched=sum(x["matched_claims"] for x in records)
    confirmations=sum(x["observed_status"]=="confirmed" for x in records)
    false=sum(x["observed_status"]=="confirmed" and x["expected_status"]!="confirmed" for x in records)
    summary={"suite":"fixed synthetic deterministic narrow-count acceptance","cases":len(records),
             "status_matches":sum(x["observed_status"]==x["expected_status"] for x in records),
             "labelled_claims":expected,"extracted_claims":extracted,"matched_claims":matched,
             "fixture_precision":matched/extracted if extracted else None,
             "fixture_recall":matched/expected if expected else None,
             "confirmed_findings":confirmations,"false_confirmations":false,
             "false_confirmation_rate":false/confirmations if confirmations else None,
             "statuses":dict(Counter(x["observed_status"] for x in records)),
             "s13_detected":next(x["observed_status"]=="inconsistent" for x in records if x["id"]=="S13"),"external_ai_used":False,"student_data_used":False,
             "limitation":"Rule-conforming synthetic cases only; no general scientific prose or table understanding, real-world accuracy, or code execution measured."}
    (out/"summary.json").write_text(json.dumps(summary,indent=2)+"\n")
    (out/"case-results.json").write_text(json.dumps(records,indent=2)+"\n")
    print(json.dumps(summary,indent=2))

if __name__=="__main__": main()
