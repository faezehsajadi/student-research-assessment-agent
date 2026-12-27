"""Synthetic regression for slide-level section text matching."""
from pathlib import Path
import tempfile,unittest,zipfile
from research_review.validators import evaluate

class SectionLabelTests(unittest.TestCase):
    def test_exact_line_in_multi_line_slide(self):
        with tempfile.TemporaryDirectory() as d:
            r=Path(d)
            with zipfile.ZipFile(r/"demo.pptx","w") as z:
                z.writestr("ppt/slides/slide1.xml",'<p:sld xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><a:t>Research methodology</a:t><a:t>Fictional test cases and saved results</a:t></p:sld>')
            c={"id":"method","label":"Locate expected section label","kind":"section","path":"demo.pptx","heading":"Research methodology","points":0}
            yes=evaluate(r,c)
            self.assertEqual(yes.status,"confirmed")
            self.assertIn("slide file 1",yes.evidence[0])
            self.assertIn("style",yes.detail)
            c["heading"]="methodology"
            no=evaluate(r,c)
            self.assertEqual(no.status,"human_review")

if __name__=="__main__": unittest.main()
