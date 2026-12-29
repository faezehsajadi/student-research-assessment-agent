"""Synthetic DOCX section checks. No submitted papers or Word installation needed."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import zipfile

from research_review.extractors import WORD
from research_review.intake import InputError
from research_review.rubric import load_rubric
from research_review.validators import evaluate


class WordHeadingTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.rule = {"kind": "section", "id": "methods", "label": "Methods",
                     "path": "demo.docx", "heading": "Methods", "heading_level": 2,
                     "points": 0}

    def document(self, *style_ids, styles=True, separator=""):
        # These style IDs are local to this document. Even 'Heading2' can be misleading.
        ns = WORD[1:-1]
        body = "<w:p/>" + "".join(
            f'<w:p><w:pPr><w:pStyle w:val="{sid}"/></w:pPr>'
            f'<w:r><w:t>Meth</w:t></w:r><w:r>{separator}<w:t>ods</w:t></w:r></w:p>'
            for sid in style_ids
        )
        with zipfile.ZipFile(self.root / "demo.docx", "w") as z:
            z.writestr("word/document.xml",
                       f'<w:document xmlns:w="{ns}"><w:body>{body}</w:body></w:document>')
            if styles:
                z.writestr("word/styles.xml", f'<w:styles xmlns:w="{ns}">'
                           '<w:style w:type="paragraph" w:styleId="Heading2"><w:name w:val="Normal"/></w:style>'
                           '<w:style w:type="paragraph" w:styleId="42"><w:name w:val="heading 2"/></w:style>'
                           '<w:style w:type="paragraph" w:styleId="H1"><w:name w:val="Heading 1"/></w:style>'
                           '<w:style w:type="character" w:styleId="inline"><w:name w:val="Heading 2"/></w:style>'
                           '<w:style w:type="paragraph" w:styleId="dup"><w:name w:val="Heading 2"/></w:style>'
                           '<w:style w:type="paragraph" w:styleId="dup"><w:name w:val="Normal"/></w:style>'
                           '</w:styles>')

    def test_find_styled_label_after_plain_text_and_empty_paragraph(self):
        self.document("Heading2", "42")
        finding = evaluate(self.root, self.rule)
        self.assertEqual(finding.status, "confirmed")
        self.assertEqual(finding.evidence, ["demo.docx:paragraph 3"])
        self.assertIn("Heading 2", finding.detail)
        self.assertIn("layout", finding.next_step)
        self.assertIsNone(finding.suggested_points)

    def test_presence_is_independent_of_heading_style(self):
        for sid, styles in [("Heading2", True), ("inline", True), ("H1", True),
                            ("unknown", True), ("dup", True), ("42", False)]:
            with self.subTest(sid=sid, styles=styles):
                self.document(sid, styles=styles)
                finding = evaluate(self.root, dict(self.rule, auto_points=True, points=1))
                self.assertEqual(finding.status, "human_review")
                self.assertEqual(finding.evidence, ["demo.docx:paragraph 2"])
                self.assertIsNone(finding.suggested_points)
                plain = self.rule.copy()
                del plain["heading_level"]
                self.assertEqual(evaluate(self.root, plain).status, "confirmed")

    def test_separators_do_not_join_words_into_a_label(self):
        for tag in ("tab", "ptab", "br", "cr"):
            with self.subTest(tag=tag):
                self.document("42", separator=f"<w:{tag}/>")
                finding = evaluate(self.root, dict(self.rule, auto_points=True, points=1))
                self.assertEqual(finding.status, "human_review")
                self.assertIsNone(finding.suggested_points)

    def test_markdown_heading_cannot_prove_word_style(self):
        (self.root / "demo.md").write_text("## Methods\n", encoding="utf-8")
        finding = evaluate(self.root, dict(self.rule, path="demo.md"))
        self.assertEqual(finding.status, "human_review")

    def test_rubric_requires_integer_heading_levels_one_to_nine(self):
        path = self.root / "rubric.json"
        for level in range(1, 10):
            rule = dict(self.rule, heading_level=level)
            path.write_text(json.dumps({"criteria": [rule]}), encoding="utf-8")
            with self.subTest(level=level):
                self.assertEqual(load_rubric(path)["criteria"], [rule])
        for level in [0, 10, 2.0, True, None, "2"]:
            rule = dict(self.rule, heading_level=level)
            path.write_text(json.dumps({"criteria": [rule]}), encoding="utf-8")
            with self.subTest(level=level), self.assertRaises(InputError):
                load_rubric(path)
