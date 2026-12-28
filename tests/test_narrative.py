import json
from pathlib import Path
import shutil
import tempfile
import unittest
import zipfile
from xml.sax.saxutils import escape

from research_review.agent import review
from research_review.batch import batch_review
from research_review.narrative import extract_claims
from research_review.rubric import load_rubric
from research_review.intake import InputError
from research_review.reporting import html_report, markdown

ROOT = Path(__file__).resolve().parents[1]
RUBRIC = ROOT / "rubrics/narrative_count_pilot.json"
CLAIM = "18 of 20 test cases passed in synthetic-run-01."

def copy_case(base):
    case = Path(base) / "case"
    shutil.copytree(ROOT / "examples/complete", case)
    return case

def finding(case, rubric=RUBRIC):
    return next(f for f in review(case,rubric)["findings"] if f["id"]=="narrative_pass_count")

def set_results(case, line, suffix=""):
    (case / "paper.md").write_text("# Synthetic study\n\n## Results\n" + line + "\n" + suffix, encoding="utf-8")

def docx(case, line, style="Heading1"):
    with zipfile.ZipFile(case / "paper.docx","w") as z:
        z.writestr("word/document.xml",
            '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>'
            f'<w:p><w:pPr><w:pStyle w:val="{style}"/></w:pPr><w:r><w:t>Results</w:t></w:r></w:p>'
            f'<w:p><w:r><w:t>{escape(line)}</w:t></w:r></w:p>'
            '</w:body></w:document>')

class NarrativeCountTests(unittest.TestCase):
    def test_s13_three_way_comparison_and_exact_span(self):
        with tempfile.TemporaryDirectory() as d:
            case=copy_case(d)
            p=case/"paper.md";p.write_text(p.read_text().replace("18 of 20","20 of 20"))
            report=review(case,RUBRIC)
            f=finding(case)
            self.assertEqual(f["status"],"inconsistent")
            self.assertEqual(f["provenance"]["counts"],{
                "manuscript":{"tested":20,"passed":20},
                "structured":{"tested":20,"passed":18},
                "observed":{"tested":20,"passed":18}})
            src=f["provenance"]["claims"][0]["source"]
            line=p.read_text().splitlines()[int(src["locator"].rsplit(" ",1)[1])-1]
            self.assertEqual(line[src["start_char"]:src["end_char"]],src["excerpt"])
            self.assertIn(src["excerpt"],html_report(report))
            self.assertIn(src["excerpt"],markdown(report))
            self.assertEqual(report["max_points"],100)
            self.assertIsNone(f["suggested_points"])
            self.assertTrue(f["provenance"]["binding"]["results_sha256"])

    def test_matching_baseline(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(finding(copy_case(d))["status"],"confirmed")

    def test_wrong_run_withholds_numeric_comparison(self):
        with tempfile.TemporaryDirectory() as d:
            case=copy_case(d);set_results(case,CLAIM.replace("synthetic-run-01","other-run"))
            f=finding(case)
            self.assertEqual(f["status"],"human_review")
            self.assertIsNone(f["provenance"]["counts"])

    def test_unsupported_or_ambiguous_prose(self):
        samples=[
            "The target is 18 of 20 test cases passed in synthetic-run-01.",
            "If verified, 18 of 20 test cases passed in synthetic-run-01.",
            '>' + CLAIM,
            '    ' + CLAIM,
            '```\n' + CLAIM + '\n```',
            "18 of 20 test cases passed.",
            "20 of 18 test cases passed in synthetic-run-01.",
            CLAIM+" "+CLAIM,
            CLAIM+" This was a target."
        ]
        with tempfile.TemporaryDirectory() as d:
            case=copy_case(d)
            for line in samples:
                with self.subTest(line=line):
                    set_results(case,line)
                    self.assertEqual(finding(case)["status"],"human_review")

    def test_duplicate_or_malformed_evidence_never_confirmed(self):
        with tempfile.TemporaryDirectory() as d:
            case=copy_case(d)
            p=case/"results.csv";original=p.read_text()
            p.write_text(original+original.splitlines()[1]+"\n")
            self.assertEqual(finding(case)["status"],"human_review")
            p.write_text(original.replace("true","unknown"))
            self.assertEqual(finding(case)["status"],"human_review")

    def test_structured_duplicate_keys_never_confirmed(self):
        with tempfile.TemporaryDirectory() as d:
            case=copy_case(d);(case/"claims.json").write_text('{"run_id":"synthetic-run-01","passed":20,"passed":18,"tested":20}')
            self.assertEqual(finding(case)["status"],"human_review")

    def test_missing_data(self):
        with tempfile.TemporaryDirectory() as d:
            case=copy_case(d);(case/"results.csv").unlink()
            f=finding(case);self.assertEqual(f["status"],"missing")
            self.assertTrue(f["provenance"]["claims"])

    def test_docx_body_paragraph_and_heading(self):
        with tempfile.TemporaryDirectory() as d:
            case=copy_case(d);docx(case,CLAIM)
            r=json.loads(RUBRIC.read_text());r["criteria"][-1]["manuscript_path"]="paper.docx"
            rubric=Path(d)/"rubric.json";rubric.write_text(json.dumps(r))
            f=finding(case,rubric)
            self.assertEqual(f["status"],"confirmed")
            self.assertEqual(f["provenance"]["claims"][0]["source"]["locator"],"paper.docx:body paragraph 2")
            docx(case,CLAIM,"Normal")
            self.assertEqual(finding(case,rubric)["status"],"human_review")

    def test_rubric_forbids_graded_or_duplicate_artifact_pilot(self):
        with tempfile.TemporaryDirectory() as d:
            for update in ({"auto_points":True},{"points":1},{"manifest_path":"claims.json"}):
                r=json.loads(RUBRIC.read_text());r["criteria"][-1].update(update)
                p=Path(d)/"rubric.json";p.write_text(json.dumps(r))
                with self.assertRaises(InputError):load_rubric(p)

    def test_revision_cache_rechecks_paper_and_reuses_unchanged(self):
        with tempfile.TemporaryDirectory() as d:
            base=Path(d);sub=base/"cohort";sub.mkdir();case=copy_case(sub)
            manifest=sub/"cohort.json";manifest.write_text(json.dumps({"submissions":[{"id":"S13","path":"case"}]}))
            out=base/"out"
            first=batch_review(manifest,RUBRIC,out)
            self.assertEqual(first["total_rechecked"],12)
            again=batch_review(manifest,RUBRIC,out)
            self.assertEqual(again["total_reused"],12)
            p=case/"paper.md";p.write_text(p.read_text().replace("18 of 20","20 of 20"))
            revised=batch_review(manifest,RUBRIC,out)
            self.assertGreater(revised["total_reused"],0)
            report=(out/revised["submissions"][0]["report"]).with_name("review.json")
            f=json.loads(report.read_text())["findings"][-1]
            self.assertEqual(f["status"],"inconsistent")
            self.assertEqual(f["provenance"]["counts"]["manuscript"]["passed"],20)
