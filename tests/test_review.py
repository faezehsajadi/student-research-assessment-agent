import json, shutil, tempfile, unittest, zipfile
from pathlib import Path
from research_review.agent import review
from research_review.intake import safe_file, InputError
from research_review.extractors import extract
from research_review.ai_review import advisory_review
from research_review.reporting import save_reports, html_report

ROOT=Path(__file__).resolve().parents[1]
RUBRIC=ROOT/"rubrics/generic_research_project.json"
EXAMPLES=ROOT/"examples"

class ReviewTests(unittest.TestCase):
    def test_complete(self):
        r=review(EXAMPLES/"complete",RUBRIC)
        self.assertEqual(r["counts"],{"confirmed":9,"human_review":2})
        self.assertEqual(r["max_points"],100)
        self.assertEqual(r["suggested_points_subtotal"],55)
        self.assertEqual(r["suggested_max"],55)
        self.assertEqual(r["stage"],"draft_requires_instructor_approval")

    def test_inconsistent_and_missing(self):
        r=review(EXAMPLES/"inconsistent",RUBRIC)
        f={x["id"]:x for x in r["findings"]}
        self.assertEqual(f["passed"]["status"],"inconsistent")
        self.assertIn("Reported count: 20; saved evidence count: 18",f["passed"]["detail"])
        self.assertEqual(f["refs"]["status"],"missing")
        self.assertIsNone(f["method_quality"]["suggested_points"])

    def copy_case(self,path):
        dest=Path(path)/"case"
        shutil.copytree(EXAMPLES/"complete",dest)
        return dest

    def test_run_mismatch(self):
        with tempfile.TemporaryDirectory() as d:
            case=self.copy_case(d)
            p=case/"results.csv";p.write_text(p.read_text().replace("synthetic-run-01","other-run"))
            f={x["id"]:x for x in review(case,RUBRIC)["findings"]}
            self.assertEqual(f["passed"]["status"],"inconsistent")
            self.assertIn("run IDs",f["passed"]["detail"])

    def test_duplicate_cases_not_counted(self):
        with tempfile.TemporaryDirectory() as d:
            case=self.copy_case(d)
            p=case/"results.csv";p.write_text(p.read_text()+p.read_text().splitlines()[1]+"\n")
            f={x["id"]:x for x in review(case,RUBRIC)["findings"]}
            self.assertEqual(f["tested"]["status"],"human_review")

    def test_invalid_rows(self):
        with tempfile.TemporaryDirectory() as d:
            case=self.copy_case(d)
            p=case/"results.csv";p.write_text(p.read_text().replace("true","not measured"))
            f={x["id"]:x for x in review(case,RUBRIC)["findings"]}
            self.assertEqual(f["passed"]["status"],"human_review")

    def test_missing_metric_is_not_measured(self):
        with tempfile.TemporaryDirectory() as d:
            case=self.copy_case(d)
            p=case/"claims.json";obj=json.loads(p.read_text());obj["passed"]=None;p.write_text(json.dumps(obj))
            f={x["id"]:x for x in review(case,RUBRIC)["findings"]}
            self.assertEqual(f["passed"]["status"],"missing")

    def test_path_traversal(self):
        for path in ("../outside.txt","/etc/passwd","C:/test.txt","a\\b"):
            with self.subTest(path=path), self.assertRaises(InputError):
                safe_file(EXAMPLES/"complete",path)

    def test_symlink_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            case=self.copy_case(d); (case/"link").symlink_to(Path(d)/"outside")
            with self.assertRaises(InputError): safe_file(case,"link")

    def test_docx_adapter(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            with zipfile.ZipFile(root/"paper.docx","w") as z:
                z.writestr("word/document.xml",'<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>Methods</w:t></w:r></w:p></w:body></w:document>')
            spans=extract(root,"paper.docx");self.assertEqual(spans[0].text,"Methods")
            self.assertIn("paragraph 1",spans[0].location)

    def test_pptx_adapter(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            with zipfile.ZipFile(root/"slides.pptx","w") as z:
                z.writestr("ppt/slides/slide1.xml",'<p:sld xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><a:t>Results</a:t></p:sld>')
            self.assertEqual(extract(root,"slides.pptx")[0].text,"Results")

    def test_local_advice_is_provisional_and_quote_checked(self):
        def fake(model,prompt):
            return {"findings":[{"excerpt_id":"1","quote":"# Synthetic experiment","observation":"Review scope","next_step":"Check assumptions"},
                                {"excerpt_id":"1","quote":"fabricated quote","observation":"bad","next_step":"bad"}]}
        findings=advisory_review(EXAMPLES/"complete",json.loads(RUBRIC.read_text()),"offline-model",chat=fake)
        self.assertEqual(len(findings),1);self.assertEqual(findings[0].status,"human_review")
        self.assertIsNone(findings[0].suggested_points)

    def test_report_html_escapes_content(self):
        r=review(EXAMPLES/"complete",RUBRIC)
        r["rubric"]="<script>alert(1)</script>"
        html=html_report(r)
        self.assertNotIn("<script>alert(1)</script>",html)
        self.assertIn("Download approved CSV",html)
        with tempfile.TemporaryDirectory() as d:
            save_reports(r,Path(d));self.assertEqual({x.name for x in Path(d).iterdir()},{"review.json","review.md","review.html"})

if __name__=="__main__": unittest.main()
