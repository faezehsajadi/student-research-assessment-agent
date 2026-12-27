import json,shutil,tempfile,unittest
from pathlib import Path
from research_review.batch import batch_review
from research_review.intake import InputError

ROOT=Path(__file__).resolve().parents[1]
class BatchTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.root=Path(self.tmp.name)/"cohort"
        shutil.copytree(ROOT/"examples",self.root,ignore=shutil.ignore_patterns("reports","__pycache__"))
        self.out=Path(self.tmp.name)/"review"
        self.rubric=Path(self.tmp.name)/"rubric.json"
        shutil.copy(ROOT/"rubrics/generic_research_project.json",self.rubric)
    def tearDown(self):self.tmp.cleanup()
    def runbatch(self):return batch_review(self.root/"cohort.json",self.rubric,self.out)
    def test_first_run_and_unchanged(self):
        first=self.runbatch()
        self.assertEqual(first["total_rechecked"],22)
        self.assertEqual(first["total_reused"],0)
        second=self.runbatch()
        self.assertEqual(second["total_rechecked"],0)
        self.assertEqual(second["total_reused"],22)
        self.assertTrue(all(x["mode"]=="unchanged" for x in second["submissions"]))
    def test_recheck_only_dependencies_and_preserve_original(self):
        first=self.runbatch()
        old=first["submissions"][1]["report"]
        claim=self.root/"inconsistent/claims.json"
        value=json.loads(claim.read_text());value["passed"]=18;claim.write_text(json.dumps(value))
        second=self.runbatch()
        self.assertEqual(second["submissions"][0]["mode"],"unchanged")
        self.assertEqual(second["submissions"][1]["mode"],"updated")
        self.assertEqual(second["submissions"][1]["counts"].get("inconsistent",0),0)
        self.assertLess(second["total_rechecked"],11)
        self.assertGreater(second["total_reused"],0)
        self.assertTrue((self.out/old).is_file())
    def test_changed_rubric_invalidates(self):
        self.runbatch()
        r=json.loads(self.rubric.read_text());r["version"]="2";self.rubric.write_text(json.dumps(r))
        self.assertEqual(self.runbatch()["total_rechecked"],22)
    def test_missing_file_becomes_present(self):
        self.runbatch()
        shutil.copy(self.root/"complete/references.bib",self.root/"inconsistent/references.bib")
        r=self.runbatch();self.assertEqual(r["submissions"][1]["counts"].get("missing",0),0)
    def test_duplicate_identifiers_rejected(self):
        manifest=self.root/"cohort.json";d=json.loads(manifest.read_text());d["submissions"][1]["id"]=d["submissions"][0]["id"];manifest.write_text(json.dumps(d))
        with self.assertRaises(InputError):self.runbatch()
    def test_bad_submission_does_not_abort_batch(self):
        manifest=self.root/"cohort.json";d=json.loads(manifest.read_text());d["submissions"][1]["path"]="../forbidden";manifest.write_text(json.dumps(d))
        r=self.runbatch();self.assertEqual(r["submissions"][0]["mode"],"reviewed");self.assertEqual(r["submissions"][1]["mode"],"error")
    def test_private_output_location(self):
        with self.assertRaises(InputError):batch_review(self.root/"cohort.json",self.rubric,self.root/"out")

if __name__=="__main__":unittest.main()
