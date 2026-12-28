"""Only synthetic exports. Field checks say nothing about publication authenticity."""
import json
import tempfile
import unittest
from pathlib import Path

from research_review.agent import review


class BibliographyTests(unittest.TestCase):
    def check(self, filename, text):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / filename).write_text(text, encoding="utf-8")
            rubric = root / "rubric.json"
            rubric.write_text(json.dumps({"criteria": [
                {"id": "refs", "label": "Reference fields", "kind": "bibliography",
                 "path": filename, "points": 0}
            ]}), encoding="utf-8")
            report = review(root, rubric)
        finding, = report["findings"]
        self.assertEqual(finding["evidence"], [filename])
        self.assertIn("authenticity is unverified", finding["detail"])
        self.assertIsNone(finding["suggested_points"])
        return finding

    def test_bibtex_multiline_values_and_embedded_field_names(self):
        text = r'''% Synthetic examples
@article{first,
  title = {An {Illustrative} Study,
           year = {not a field}},
  author = "Example, A. and Example, B.", year = 2026,
}
@misc(second, TITLE="A \"quoted\" {title}", author={Example}, year="2025")
'''
        finding = self.check("sample.bib", text)
        self.assertEqual(finding["status"], "confirmed")
        self.assertIn("2 records", finding["detail"])

    def test_bibtex_does_not_overwrite_duplicates_or_fill_empty_values(self):
        finding = self.check("sample.bib", """
@book{one, title={First}, author={Example}, year={2026}}
@misc{two, title = {Private placeholder}, TITLE="Another", author={  }}
""")
        self.assertEqual(finding["status"], "inconsistent")
        self.assertIn("Record 2", finding["detail"])
        self.assertIn("duplicate title", finding["detail"])
        self.assertIn("missing author, year", finding["detail"])
        self.assertNotIn("Private placeholder", finding["detail"])

    def test_ris_repeatable_authors_and_aliases(self):
        text = ("TY  - JOUR\nAU  - Example, A.\nAU  - Example, B.\n"
                "TI  - First\nPY  - 2026\nKW  - a\nKW  - b\nER  -\n\n"
                "TY  - BOOK\nA1  - Example\nT1  - Second\nY1  - 2025/01/01\nER  -\n")
        self.assertEqual(self.check("sample.RIS", text)["status"], "confirmed")

    def test_ris_reports_problems_by_record(self):
        finding = self.check("sample.ris", """TY  - JOUR
TI  - First
PY  - 2026
ER  -
TY  - JOUR
AU  - Example
TI  - Second
PY  - 2025
PY  - 2026
ER  -
""")
        self.assertEqual(finding["status"], "inconsistent")
        self.assertIn("Record 1", finding["detail"])
        self.assertIn("missing author", finding["detail"])
        self.assertIn("Record 2", finding["detail"])
        self.assertIn("duplicate year", finding["detail"])

    def test_empty_and_incomplete_exports(self):
        self.assertEqual(self.check("empty.ris", " \n")["status"], "missing")
        partial = self.check("sample.bib", "@misc{one,title={Synthetic}}")
        self.assertEqual(partial["status"], "missing")
        self.assertIn("missing author, year", partial["detail"])

    def test_malformed_records_need_review_even_after_a_complete_record(self):
        for filename, text in [
            ("sample.ris", "TY  - JOUR\nTI  - No end marker"),
            ("sample.bib", '@misc{ok, title="Example", year=2026, author={Example}}\n@misc{bad, title={'),
            ("sample.bib", "not an export"),
        ]:
            with self.subTest(text=text):
                self.assertEqual(self.check(filename, text)["status"], "human_review")

    def test_details_are_bounded_but_the_whole_export_is_checked(self):
        text = "TY  - JOUR\nTI  - Synthetic\nER  -\n" * 12
        text += "TY  - BOOK\nTI  - One\nTI  - Two\nER  -\n"
        result = self.check("many.ris", text)
        self.assertEqual(result["status"], "inconsistent")
        self.assertIn("3 further records", result["detail"])
        self.assertNotIn("Record 11", result["detail"])

    def test_bibtex_author_fields_cannot_repeat(self):
        result = self.check("many.bib", """
@book{fixture, title={Example}, author={One}, author={Two}, year=2026}
""")
        self.assertEqual(result["status"], "inconsistent")
        self.assertIn("duplicate author", result["detail"])
