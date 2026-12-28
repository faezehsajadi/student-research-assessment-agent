"""Private Markdown, JSON and offline interactive HTML review artifacts."""
from html import escape
from pathlib import Path
import json

LABELS={"confirmed":"Confirmed","inconsistent":"Inconsistent","missing":"Missing","human_review":"Human review"}
def evidence_lines(finding):
    lines = list(finding["evidence"])
    provenance = finding.get("provenance") or {}
    for claim in provenance.get("claims", []):
        source = claim["source"]
        lines.append(f'Exact claim ({source["locator"]}): "{source["excerpt"]}"')
    return lines

def markdown(report):
    def cell(s): return str(s).replace("|","\\|").replace("\n"," ")
    lines=["# Student Research Assessment Agent — draft review","",f"Rubric: {report['rubric']} ({report['rubric_version']})",
           "", "**Not a final grade.** Confirmed means the configured check passed on supplied evidence only.","",
           "| Criterion | Status | Detail | Evidence | Suggested / max | Next step |",
           "|---|---|---|---|---|---|"]
    for f in report["findings"]:
        sug="Manual" if f["suggested_points"] is None else str(f["suggested_points"])
        cols=[f["criterion"],LABELS[f["status"]],f["detail"],"; ".join(evidence_lines(f)) or "None",f"{sug} / {f['max_points']}",f["next_step"]]
        lines.append("| "+" | ".join(map(cell,cols))+" |")
    lines.extend(["","## Decision boundary","",f"Mechanical suggestions: {report['suggested_points_subtotal']} / {report['suggested_max']} available automated points.","No final grade is calculated. The instructor must review every criterion. No student code was executed."])
    return "\n".join(lines)+"\n"

def html_report(report):
    rows=[]
    build_label = "v0.2 narrative-count development pilot" if any(f.get("provenance", {}).get("schema_version") == "narrative-count-1" for f in report["findings"]) else "v0.1 prototype"
    for f in report["findings"]:
        markup=f'<span class="status {f["status"]}">{LABELS[f["status"]]}</span>'
        score="—" if f["suggested_points"] is None else escape(str(f["suggested_points"]))
        if f["max_points"]>0:
            field=f'<input class="score" data-id="{escape(f["id"],quote=True)}" type="number" min="0" max="{f["max_points"]}" step="0.01" aria-label="Final points: {escape(f["criterion"],quote=True)}" placeholder="—">'
        else: field="Advisory"
        evidence="<br>".join(escape(x) for x in evidence_lines(f)) or "No evidence supplied"
        rows.append(f'<tr data-status="{f["status"]}"><td><b>{escape(f["criterion"])}</b><small>{escape(f["id"])}</small></td><td>{markup}</td><td>{escape(f["detail"])}<details><summary>Evidence</summary>{evidence}</details></td><td>{escape(f["next_step"])}</td><td>{score} / {f["max_points"]}</td><td>{field}</td></tr>')
    cards="".join(f'<div class="card"><span class="status {k}">{v}</span><strong>{report["counts"].get(k,0)}</strong></div>' for k,v in LABELS.items())
    # Escape JSON script delimiters; report values never enter executable source.
    data=json.dumps({"rubric":report["rubric"],"version":report["rubric_version"],"max_points":report["max_points"]},ensure_ascii=True).replace("<","\\u003c").replace(">","\\u003e").replace("&","\\u0026")
    return rf"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; object-src 'none'; base-uri 'none'; form-action 'none'"><title>Student Research Assessment Agent</title>
<style>
*{{box-sizing:border-box}}body{{font:15px system-ui,sans-serif;color:#182e43;background:#f3f6fa;margin:0}}header{{background:#162f46;color:#fff;padding:32px max(5vw,20px)}}header h1{{margin:0;font-size:30px}}header p{{color:#c7deeb;margin:8px 0 0}}main{{max-width:1500px;margin:24px auto;padding:0 24px}}.banner{{padding:15px 20px;background:#fff0d5;border:1px solid #e7b960;border-radius:12px;margin-bottom:20px}}.cards{{display:grid;grid-template-columns:repeat(4,1fr);gap:12px}}.card{{padding:18px;background:white;border:1px solid #dce5ef;border-radius:12px;display:grid;gap:9px}}.card strong{{font-size:32px}}.status{{display:inline-block;font-weight:700;font-size:12px;padding:6px 9px;border-radius:8px;white-space:nowrap}}.confirmed{{background:#def3e6;color:#176642}}.inconsistent{{background:#fce6e4;color:#a62b26}}.missing{{background:#fff0d8;color:#87540f}}.human_review{{background:#e9e7fa;color:#504496}}.bar{{display:flex;justify-content:space-between;align-items:center;margin:24px 0 12px;gap:15px;flex-wrap:wrap}}select,button,input{{font:inherit;border:1px solid #aebccc;border-radius:8px;padding:8px}}button{{background:#1c7268;color:white;border:none;font-weight:700;cursor:pointer}}button:disabled{{opacity:.4;cursor:not-allowed}}.tablewrap{{overflow:auto;background:#fff;border:1px solid #dce5ef;border-radius:12px}}table{{border-collapse:collapse;width:100%;min-width:1000px}}td,th{{text-align:left;padding:14px;vertical-align:top;border-bottom:1px solid #e4eaf1;line-height:1.45}}th{{background:#edf3f8;font-size:12px;text-transform:uppercase;color:#486075}}td:nth-child(3){{max-width:410px}}td small{{display:block;color:#6b7c90}}td details{{margin-top:9px;color:#476f83;font-size:12px}}input.score{{width:84px}}.approval{{background:white;border:1px solid #dce5ef;border-radius:12px;padding:20px;margin:20px 0}}.approval h2{{margin-top:0}}.note{{color:#587084;font-size:13px}}@media(max-width:700px){{.cards{{grid-template-columns:1fr 1fr}}}}
</style></head><body><header><h1>Student Research Assessment Agent</h1><p>Local-first • Evidence-based review • {build_label}</p></header><main>
<div class="banner"><b>Draft only.</b> A confirmed check confirms only the configured evidence check. It does not validate scientific correctness. Final grading is the instructor's responsibility.</div><h2>{escape(str(report["rubric"]))}</h2><div class="cards">{cards}</div><div class="bar"><span><b>Mechanical suggestions:</b> {report["suggested_points_subtotal"]} / {report["suggested_max"]} eligible points, not a final grade</span><label>Filter <select id="filter"><option value="all">All findings</option>{''.join(f'<option value="{k}">{v}</option>' for k,v in LABELS.items())}</select></label></div>
<div class="tablewrap"><table><thead><tr><th>Criterion</th><th>Status</th><th>Finding & evidence</th><th>Next step</th><th>Suggestion</th><th>Instructor points</th></tr></thead><tbody>{''.join(rows)}</tbody></table></div>
<section class="approval"><h2>Instructor approval</h2><p class="note">Enter all final criterion scores yourself. AI advice never carries automatic points. This local report will not send email, access the LMS, or publish student information.</p><p id="total" aria-live="polite">Final score: incomplete</p><label><input id="approve" type="checkbox"> I reviewed the findings and approve the scores entered above.</label><p><button id="export" disabled>Download approved CSV</button></p></section></main>
<script id="review-data" type="application/json">{data}</script>
<script>
const metadata=JSON.parse(document.getElementById('review-data').textContent), inputs=[...document.querySelectorAll('.score')], approve=document.getElementById('approve'), button=document.getElementById('export');
function valid(x){{return x.value!==''&&Number.isFinite(Number(x.value))&&Number(x.value)>=0&&Number(x.value)<=Number(x.max)&&x.validity.valid;}}
function update(){{const complete=inputs.every(valid); const sum=inputs.reduce((s,x)=>s+Number(x.value||0),0);document.getElementById('total').textContent=complete?'Final score: '+sum.toFixed(2)+' / '+metadata.max_points:'Final score: incomplete';button.disabled=!(complete&&approve.checked);}}
inputs.forEach(x=>x.addEventListener('input',()=>{{approve.checked=false;update();}}));approve.addEventListener('change',update);
document.getElementById('filter').addEventListener('change',e=>document.querySelectorAll('tbody tr').forEach(r=>r.hidden=e.target.value!=='all'&&r.dataset.status!==e.target.value));
button.addEventListener('click',()=>{{if(button.disabled||!inputs.every(valid)||!approve.checked)return;const lines=['criterion_id,approved_points,max_points,approval',...inputs.map(x=>[x.dataset.id,Number(x.value),Number(x.max),'instructor_confirmed'].join(','))];const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([lines.join('\n')+'\n'],{{type:'text/csv'}}));a.download='approved_scores.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);}});update();
</script></body></html>"""

def save_reports(report, output: Path):
    output.mkdir(parents=True,exist_ok=True)
    (output/"review.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    (output/"review.md").write_text(markdown(report),encoding="utf-8")
    (output/"review.html").write_text(html_report(report),encoding="utf-8")
