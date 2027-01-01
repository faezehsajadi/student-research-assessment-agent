"""Only synthetic exports. Field checks say nothing about publication authenticity."""
import json
import tempfile
import unittest
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch

from research_review.agent import review
from research_review.bibliography import check_bibliography


class BibliographyTests(unittest.TestCase):
    def check(self, filename, text, *, auto_points=False, changed=False):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.export = root / filename
            data = text.encode("utf-8")
            self.export.write_bytes(data)
            rubric = root / "rubric.json"
            rubric.write_text(json.dumps({"criteria": [
                {"id": "refs", "label": "Reference fields", "kind": "bibliography",
                 "path": filename, "points": 5, "auto_points": auto_points}
            ]}), encoding="utf-8")
            report = review(root, rubric)
        fingerprint = {"file": filename, "bytes": len(data), "sha256": sha256(data).hexdigest()}
        self.assertEqual(report["file_fingerprints"], [] if changed else [fingerprint])
        finding, = report["findings"]
        self.assertEqual(finding["evidence"], [filename])
        self.assertIn("authenticity is unverified", finding["detail"])
        self.assertIsNone(finding["suggested_points"])
        self.assertEqual(report["suggested_max"], 0)
        self.assertEqual(report["suggested_points_subtotal"], 0)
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

    def test_bibtex_whitespace_inside_groups_does_not_fill_required_fields(self):
        finding = self.check("sample.bib", """
@book{one, title={{\u00a0} \u3000}, author="\u202f", year={\t}}
@book{two, title={\u3000{A title}}, author="A.\u00a0Author", year=2026}
""")
        self.assertEqual(finding["status"], "missing")
        self.assertIn("in 2 records.", finding["detail"])
        self.assertIn("Record 1: missing title, author, year.", finding["detail"])
        self.assertNotIn("Record 2:", finding["detail"])

    def test_ris_repeatable_authors_and_aliases(self):
        text = ("TY  - JOUR\nAU  - Example, A.\nAU  - Example, B.\n"
                "TI  - First\nPY  - 2026\nKW  - a\nKW  - b\nER  -\n\n"
                "TY  - BOOK\nA1  - Example\nT1  - Second\nY1  - 2025/01/01\nER  -\n")
        self.assertEqual(self.check("sample.RIS", text)["status"], "confirmed")

    def test_ris_indented_tag_cannot_fill_an_empty_title(self):
        record = "TY  - JOUR\nAU  - Example\nPY  - 2026\nTI  -\n  {}\nER  -\n"
        ambiguous = self.check("sample.ris", record.format("AB  - An abstract"), auto_points=True)
        self.assertEqual(ambiguous["status"], "human_review")
        continued = self.check("sample.ris", record.format("A title on the next line"))
        self.assertEqual(continued["status"], "confirmed")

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

    def test_bibliography_never_suggests_points(self):
        for text in ("@misc{item,author={Example},title={Sample},year=2026}",
                     "@misc{item,title={Sample}}", "@misc{item,year=2026,year=2025}"):
            with self.subTest(text=text):
                self.check("sample.bib", text, auto_points=True)

    def test_replaced_export_needs_a_fresh_review(self):
        def replace_after_read(text, suffix):
            self.export.write_text("@misc{replacement,year=2025}", encoding="utf-8")
            return check_bibliography(text, suffix)

        with patch("research_review.validators.check_bibliography", side_effect=replace_after_read):
            finding = self.check("sample.bib", "@misc{x,title={Title},author={Example},year=2026}",
                                 changed=True)
        self.assertEqual(finding["status"], "human_review")
        self.assertIn("changed", finding["detail"])

    def test_bibtex_comments_are_not_records(self):
        text = """@Comment{An example @misc{ignored, year=1999}}
@misc{one, title={Example}, author={Example}, year=2026}
@comment(A note with (parentheses))
@book{two, title="Second", year=2025}
"""
        finding = self.check("sample.bib", text)
        self.assertEqual(finding["status"], "missing")
        self.assertIn("Record 2", finding["detail"])
        self.assertIn("missing author", finding["detail"])
        self.assertEqual(self.check("sample.bib", text + "@comment{unfinished")["status"],
                         "human_review")

    def test_ris_allows_only_a_final_empty_ef_after_er(self):
        record = "TY  - JOUR\nAU  - Example\nTI  - Test\nPY  - 2026\nER  -\n"
        self.assertEqual(self.check("sample.ris", record + "EF  -\n\n")["status"], "confirmed")
        for text in ("EF  -\n", "TY  - JOUR\nEF  -\nER  -", record + "EF  - value",
                     record + "EF  -\n" + record):
            with self.subTest(text=text):
                self.assertEqual(self.check("sample.ris", text)["status"], "human_review")
