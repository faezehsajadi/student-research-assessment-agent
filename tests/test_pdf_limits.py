"""Synthetic PDF integration and resource-boundary checks (no real submissions)."""
import importlib.metadata
import json
import os
import signal
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from research_review import _pdf_worker as policy
from research_review.extractors import extract
from research_review.intake import InputError
from research_review.pdf_extract import _decode_result, extract_pdf
from research_review.validators import evaluate


def synthetic_pdf(path, text="Evidence heading"):
    """Build a tiny ordinary one-page PDF without invoking an external app."""
    stream = f"BT /F1 12 Tf 72 720 Td ({text}) Tj ET".encode("ascii")
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"\nendstream",
    ]
    content = b"%PDF-1.4\n"
    offsets = []
    for index, obj in enumerate(objects, 1):
        offsets.append(len(content))
        content += f"{index} 0 obj\n".encode() + obj + b"\nendobj\n"
    startxref = len(content)
    content += b"xref\n0 6\n0000000000 65535 f \n"
    for offset in offsets:
        content += f"{offset:010d} 00000 n \n".encode()
    content += f"trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n{startxref}\n%%EOF\n".encode()
    path.write_bytes(content)


def audited_pdf_installed():
    try:
        return importlib.metadata.version("pypdf") == policy.PDF_VERSION
    except importlib.metadata.PackageNotFoundError:
        return False


class PdfPolicyTests(unittest.TestCase):
    def test_bad_worker_output_fails_closed(self):
        for raw in (b"{}", b"not-json", b"[[true,\"text\"]]", b"[[1,\"a\"],[1,\"b\"]]",
                    b"[[101,\"out\"]]", b"[[1,123]]", b"[[1,\" \"]]"):
            with self.subTest(raw=raw), self.assertRaises(InputError):
                _decode_result(raw)
        with patch.object(policy, "MAX_RESULT_BYTES", 10), self.assertRaises(InputError):
            _decode_result(b" " * 11)
        with patch.object(policy, "MAX_PDF_TEXT_BYTES", 4), self.assertRaises(InputError):
            _decode_result(json.dumps([[1, "123"], [2, "45"]]).encode())

    def test_output_validates_order_and_text(self):
        self.assertEqual(_decode_result(b'[[1,"alpha"],[3,"beta"]]'), [(1, "alpha"), (3, "beta")])

    def test_non_linux_fails_closed(self):
        with patch("research_review.pdf_extract.sys.platform", "win32"), self.assertRaisesRegex(InputError, "Linux"):
            extract_pdf(Path("unused.pdf"))

    def test_wrong_version_rejected_before_parser_import(self):
        with patch.object(policy, "apply_limits"), patch.object(policy, "version", return_value="6.21.4"):
            self.assertEqual(policy.main(), policy.DEPENDENCY_ERROR)

    def test_wrong_compatibility_dependency_rejected_on_python_310(self):
        with patch.object(policy, "apply_limits"), patch.object(policy.sys, "version_info", (3, 10)), patch.object(policy, "version", side_effect=["7.4.2", "4.0"]):
            self.assertEqual(policy.main(), policy.DEPENDENCY_ERROR)

    def test_resource_limit_setup_failure_stops_parser(self):
        with patch.object(policy, "apply_limits", side_effect=OSError), patch.object(policy, "version") as metadata:
            self.assertEqual(policy.main(), policy.ISOLATION_ERROR)
            metadata.assert_not_called()

    @unittest.skipUnless(sys.platform == "linux", "Linux resource ceilings")
    def test_kernel_resource_limits_in_independent_process(self):
        import resource
        script = """import json, resource, sys
sys.path.insert(0, sys.argv[1])
from research_review import _pdf_worker as policy
policy.apply_limits()
print(json.dumps([resource.getrlimit(resource.RLIMIT_AS), resource.getrlimit(resource.RLIMIT_CPU),
                  resource.getrlimit(resource.RLIMIT_FSIZE), resource.getrlimit(resource.RLIMIT_CORE)]))
"""
        project = str(Path(__file__).resolve().parents[1])
        actual = json.loads(subprocess.check_output([sys.executable, "-I", "-B", "-c", script, project], timeout=5))
        for pair, maximum in zip(actual, [policy.MEMORY_BYTES, policy.CPU_SECONDS, policy.MAX_RESULT_BYTES, 0]):
            self.assertTrue(all(0 <= bound <= maximum for bound in pair))


    @unittest.skipUnless(sys.platform == "linux", "Linux resource ceilings")
    def test_memory_limit_enforced_with_small_synthetic_allocation(self):
        script = """import sys
sys.path.insert(0, sys.argv[1])
from research_review import _pdf_worker as policy
policy.MEMORY_BYTES = 48 * 1024 * 1024
policy.apply_limits()
try:
    bytearray(64 * 1024 * 1024)
except MemoryError:
    print("limited")
    raise SystemExit(0)
raise SystemExit(1)
"""
        project = str(Path(__file__).resolve().parents[1])
        result = subprocess.run([sys.executable, "-I", "-B", "-c", script, project],
                                capture_output=True, timeout=5, check=False)
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout.strip(), b"limited")

    @unittest.skipUnless(sys.platform == "linux", "Linux resource ceilings")
    def test_cpu_limit_enforced_with_bounded_synthetic_work(self):
        script = """import sys, time
sys.path.insert(0, sys.argv[1])
from research_review import _pdf_worker as policy
policy.CPU_SECONDS = 1
policy.apply_limits()
end = time.process_time() + 2
while time.process_time() < end:
    pass
raise SystemExit(1)
"""
        project = str(Path(__file__).resolve().parents[1])
        result = subprocess.run([sys.executable, "-I", "-B", "-c", script, project],
                                capture_output=True, timeout=6, check=False)
        self.assertIn(result.returncode, (-signal.SIGKILL, -signal.SIGXCPU))

    @unittest.skipUnless(sys.platform == "linux", "Linux resource ceilings")
    def test_output_file_limit_enforced_with_small_synthetic_write(self):
        script = """import sys
sys.path.insert(0, sys.argv[1])
from research_review import _pdf_worker as policy
policy.MAX_RESULT_BYTES = 1024
policy.apply_limits()
with open("output.txt", "wb") as stream:
    stream.write(b"x" * 2048)
"""
        project = str(Path(__file__).resolve().parents[1])
        with tempfile.TemporaryDirectory() as directory:
            result = subprocess.run([sys.executable, "-I", "-B", "-c", script, project], cwd=directory,
                                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5, check=False)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual((Path(directory) / "output.txt").stat().st_size, 1024)


@unittest.skipUnless(sys.platform == "linux", "PDF extraction requires Linux")
class PdfExtractionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not audited_pdf_installed():
            if os.environ.get("REQUIRE_PDF_TESTS") == "1":
                raise AssertionError("CI must install the audited PDF dependency")
            raise unittest.SkipTest("Optional audited PDF dependency is not installed")

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.path = self.root / "paper.pdf"

    def test_normal_text_and_source_location(self):
        synthetic_pdf(self.path)
        before = self.path.read_bytes()
        excerpts = extract(self.root, self.path.name)
        self.assertEqual([(e.location, e.text) for e in excerpts],
                         [("paper.pdf:page 1", "Evidence heading")])
        self.assertEqual(self.path.read_bytes(), before)

    def test_worker_command_and_environment_are_not_submission_controlled(self):
        odd_path = self.root / "paper with spaces; sample.pdf"
        synthetic_pdf(odd_path)
        original = subprocess.run
        observed = []

        def capture(command, **kwargs):
            staged = Path(kwargs["cwd"]) / "pdf_worker.py"
            self.assertEqual(staged.read_bytes(), Path(policy.__file__).read_bytes())
            self.assertEqual(staged.stat().st_mode & 0o777, 0o400)
            self.assertEqual((Path(kwargs["cwd"]) / "input.pdf").read_bytes(), odd_path.read_bytes())
            observed.append((command, kwargs.copy()))
            return original(command, **kwargs)

        with patch.dict(os.environ, {"SYNTHETIC_SECRET_MARKER": "not-a-real-secret"}):
            with patch("research_review.pdf_extract.subprocess.run", side_effect=capture):
                excerpts = extract(self.root, odd_path.name)

        self.assertEqual(excerpts[0].text, "Evidence heading")
        self.assertEqual(len(observed), 1)
        command, kwargs = observed[0]
        self.assertEqual(command, ["python3", "-I", "-B", "pdf_worker.py"])
        self.assertEqual(kwargs["executable"], sys.executable)
        self.assertTrue(Path(kwargs["executable"]).is_absolute())
        self.assertNotIn(str(odd_path), command)
        self.assertFalse(kwargs["shell"])
        self.assertTrue(kwargs["close_fds"])
        self.assertEqual(kwargs["stdin"], subprocess.DEVNULL)
        self.assertEqual(kwargs["stderr"], subprocess.DEVNULL)
        self.assertEqual(kwargs["timeout"], policy.WALL_SECONDS)
        self.assertEqual(set(kwargs["env"]), {"HOME", "TMPDIR", "LANG", "PATH"})
        self.assertEqual(kwargs["env"]["PATH"], str(Path(sys.executable).parent))
        self.assertTrue((Path(kwargs["env"]["PATH"]) / "python3").samefile(sys.executable))
        self.assertNotIn("SYNTHETIC_SECRET_MARKER", kwargs["env"])
        self.assertNotEqual(Path(kwargs["cwd"]), self.root)

    def test_submission_named_worker_script_is_never_used(self):
        # A harmless marker script supplied alongside the PDF must not run.
        (self.root / "pdf_worker.py").write_text("raise SystemExit(99)\n")
        synthetic_pdf(self.path)
        self.assertEqual(extract(self.root, self.path.name)[0].text, "Evidence heading")

    def test_missing_trusted_worker_stops_before_launch(self):
        synthetic_pdf(self.path)
        with patch.object(policy, "__file__", str(self.root / "missing-worker.py")):
            with patch("research_review.pdf_extract.subprocess.run") as launch:
                with self.assertRaisesRegex(InputError, "Trusted PDF worker unavailable"):
                    extract(self.root, self.path.name)
                launch.assert_not_called()

    def test_relative_interpreter_stops_before_launch(self):
        synthetic_pdf(self.path)
        with patch("research_review.pdf_extract.sys.executable", "python"):
            with patch("research_review.pdf_extract.subprocess.run") as launch:
                with self.assertRaisesRegex(InputError, "Trusted Python interpreter unavailable"):
                    extract(self.root, self.path.name)
                launch.assert_not_called()

    def test_wrong_interpreter_alias_stops_before_launch(self):
        synthetic_pdf(self.path)
        with patch("research_review.pdf_extract.Path.samefile", return_value=False):
            with patch("research_review.pdf_extract.subprocess.run") as launch:
                with self.assertRaisesRegex(InputError, "Trusted Python interpreter alias unavailable"):
                    extract(self.root, self.path.name)
                launch.assert_not_called()

    def test_malformed_pdf_and_manual_review(self):
        self.path.write_bytes(b"not a PDF")
        with self.assertRaisesRegex(InputError, "manual review"):
            extract(self.root, self.path.name)
        criterion = {"id": "test-pdf", "label": "PDF heading", "kind": "section",
                     "path": self.path.name, "heading": "Evidence heading", "points": 5}
        result = evaluate(self.root, criterion)
        self.assertEqual(result.status, "human_review")
        self.assertIsNone(result.suggested_points)

    def test_oversized_input_is_rejected(self):
        with self.path.open("wb") as out:
            out.truncate(policy.MAX_PDF_BYTES + 1)
        with self.assertRaises(InputError):
            extract(self.root, self.path.name)

    def test_encrypted_pdf_rejected(self):
        from pypdf import PdfWriter
        writer = PdfWriter()
        writer.add_blank_page(width=100, height=100)
        writer.encrypt("synthetic-test")
        with self.path.open("wb") as dest:
            writer.write(dest)
        with self.assertRaisesRegex(InputError, "Encrypted PDF"):
            extract(self.root, self.path.name)

    def test_page_limit_rejected(self):
        from pypdf import PdfWriter
        writer = PdfWriter()
        for _ in range(policy.MAX_PDF_PAGES + 1):
            writer.add_blank_page(width=100, height=100)
        with self.path.open("wb") as dest:
            writer.write(dest)
        with self.assertRaisesRegex(InputError, "budget exceeded"):
            extract(self.root, self.path.name)

    def test_timeout_flags_for_manual_review(self):
        synthetic_pdf(self.path)
        # Tighten only the parent timeout on a harmless ordinary PDF.
        with patch.object(policy, "WALL_SECONDS", 0.001), self.assertRaisesRegex(InputError, "timed out"):
            extract(self.root, self.path.name)


if __name__ == "__main__":
    unittest.main()
