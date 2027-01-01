"""Resource-bounded PDF extraction; never run PDF parsing in the review process."""
from __future__ import annotations

import json
import os
from pathlib import Path
import stat
import subprocess
import sys
from tempfile import TemporaryDirectory

from . import _pdf_worker as policy
from .intake import InputError


def _snapshot(source: Path, destination: Path) -> None:
    # Linux only. Refuse non-regular files (including a final symlink) and
    # read at most the allowed size, even if a file grows after intake.
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
    try:
        descriptor = os.open(source, flags)
        with os.fdopen(descriptor, "rb") as handle:
            if not stat.S_ISREG(os.fstat(handle.fileno()).st_mode):
                raise InputError("PDF must be a regular file; manual review required")
            data = handle.read(policy.MAX_PDF_BYTES + 1)
        if len(data) > policy.MAX_PDF_BYTES:
            raise InputError("PDF exceeds the 20 MiB limit; manual review required")
        destination.write_bytes(data)
        destination.chmod(0o400)
    except OSError as exc:
        raise InputError("Could not snapshot the PDF; manual review required") from exc


def _decode_result(raw: bytes) -> list[tuple[int, str]]:
    if len(raw) > policy.MAX_RESULT_BYTES:
        raise InputError("PDF worker exceeded output budget; manual review required")
    try:
        pages = json.loads(raw)
        if not isinstance(pages, list) or len(pages) > policy.MAX_PDF_PAGES:
            raise ValueError("Invalid page list")
        previous = total = 0
        out = []
        for record in pages:
            if not isinstance(record, list) or len(record) != 2:
                raise ValueError("Invalid page record")
            index, text = record
            if (type(index) is not int or not previous < index <= policy.MAX_PDF_PAGES
                    or not isinstance(text, str) or not text.strip()):
                raise ValueError("Invalid page data")
            total += len(text.encode("utf-8"))
            if total > policy.MAX_PDF_TEXT_BYTES:
                raise ValueError("Text budget exceeded")
            previous = index
            out.append((index, text))
        return out
    except (ValueError, UnicodeError) as exc:
        raise InputError("Invalid or oversized PDF worker result; manual review required") from exc


def extract_pdf(source: Path) -> list[tuple[int, str]]:
    if sys.platform != "linux":
        raise InputError("Resource-bounded PDF extraction requires Linux; manual review required")

    # Select only the interpreter that is already running this trusted
    # application, not a program supplied by the submission or found on PATH.
    # Preserve the absolute virtual-environment interpreter pathname.
    interpreter = Path(sys.executable)
    if not interpreter.is_absolute() or not interpreter.is_file():
        raise InputError("Trusted Python interpreter unavailable; manual review required")
    # Python uses argv[0] and PATH to identify its virtual environment.
    # Require the fixed python3 name to identify the very same interpreter.
    # No inherited PATH and no lookup in a submission directory are used.
    try:
        if not (interpreter.parent / "python3").samefile(interpreter):
            raise OSError("Fixed interpreter name does not identify the trusted runtime")
    except OSError as exc:
        raise InputError("Trusted Python interpreter alias unavailable; manual review required") from exc

    with TemporaryDirectory(prefix="research-review-pdf-") as directory:
        root = Path(directory)
        _snapshot(source, root / "input.pdf")
        output = root / "result.json"

        # Stage a read-only copy of the installed application worker, not a
        # student-provided script. Both child input names and argv are fixed.
        # Source PDF bytes never form an executable path, option or command.
        try:
            installed_worker = Path(policy.__file__).resolve(strict=True)
            if not installed_worker.is_file():
                raise OSError("Worker is not a regular file")
            staged_worker = root / "pdf_worker.py"
            staged_worker.write_bytes(installed_worker.read_bytes())
            staged_worker.chmod(0o400)
        except OSError as exc:
            raise InputError("Trusted PDF worker unavailable; manual review required") from exc

        # No shell, no inherited account tokens, no original file path, no
        # inherited stdin or arbitrary caller arguments. This constrains resource
        # exhaustion but does NOT isolate the filesystem or network from hostile code.
        environment = {"HOME": directory, "TMPDIR": directory, "LANG": "C.UTF-8",
                       "PATH": str(interpreter.parent)}
        try:
            with output.open("wb") as result_file:
                completed = subprocess.run(
                    ["python3", "-I", "-B", "pdf_worker.py"],
                    executable=str(interpreter),
                    cwd=root,
                    env=environment,
                    stdin=subprocess.DEVNULL,
                    stdout=result_file,
                    stderr=subprocess.DEVNULL,
                    close_fds=True,
                    shell=False,
                    timeout=policy.WALL_SECONDS,
                    check=False,
                )
        except subprocess.TimeoutExpired as exc:
            raise InputError("PDF processing timed out; manual review required") from exc
        except OSError as exc:
            raise InputError("Could not start PDF worker; manual review required") from exc

        if completed.returncode != 0:
            reasons = {
                policy.DEPENDENCY_ERROR: "Audited PDF dependencies are not installed or incompatible",
                policy.LIMIT_ERROR: "Encrypted PDF or processing budget exceeded",
                policy.ISOLATION_ERROR: "PDF resource limits unavailable",
                policy.PARSE_ERROR: "PDF could not be parsed",
            }
            reason = reasons.get(completed.returncode, "PDF worker aborted or exceeded a resource limit")
            raise InputError(reason + "; manual review required")

        with output.open("rb") as result_file:
            return _decode_result(result_file.read(policy.MAX_RESULT_BYTES + 1))
