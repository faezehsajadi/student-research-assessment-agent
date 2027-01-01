"""Internal PDF parser process. Resource limits are not a security sandbox."""
from __future__ import annotations

import json
import sys
from importlib.metadata import PackageNotFoundError, version

PDF_VERSION = "7.4.2"
TYPING_EXTENSIONS_VERSION = "4.16.0"
MAX_PDF_BYTES = 20 * 1024 * 1024
MAX_PDF_TEXT_BYTES = 2 * 1024 * 1024
MAX_PDF_PAGES = 100
MAX_RESULT_BYTES = 16 * 1024 * 1024
MEMORY_BYTES = 512 * 1024 * 1024
CPU_SECONDS = 8
WALL_SECONDS = 12

# Fixed worker exit codes; never propagate PDF-controlled errors or partial data.
DEPENDENCY_ERROR = 2
LIMIT_ERROR = 3
ISOLATION_ERROR = 4
PARSE_ERROR = 5


def apply_limits() -> None:
    """Apply hard Linux resource ceilings before importing the PDF parser."""
    if sys.platform != "linux":
        raise RuntimeError("Linux resource limits are required")
    import resource

    def cap(kind: int, maximum: int) -> None:
        previous = resource.getrlimit(kind)
        budget = min([maximum] + [v for v in previous if v != resource.RLIM_INFINITY])
        resource.setrlimit(kind, (budget, budget))

    cap(resource.RLIMIT_AS, MEMORY_BYTES)
    cap(resource.RLIMIT_CPU, CPU_SECONDS)
    cap(resource.RLIMIT_FSIZE, MAX_RESULT_BYTES)
    cap(resource.RLIMIT_CORE, 0)
    cap(resource.RLIMIT_NOFILE, 64)


def main() -> int:
    try:
        apply_limits()
    except (ImportError, OSError, ValueError, RuntimeError):
        return ISOLATION_ERROR

    try:
        if version("pypdf") != PDF_VERSION:
            return DEPENDENCY_ERROR
        if sys.version_info < (3, 11) and version("typing-extensions") != TYPING_EXTENSIONS_VERSION:
            return DEPENDENCY_ERROR
        from pypdf import PdfReader, __version__
        if __version__ != PDF_VERSION:
            return DEPENDENCY_ERROR
    except (ImportError, PackageNotFoundError):
        return DEPENDENCY_ERROR

    try:
        # The parent prepares a bounded regular-file snapshot in a private
        # temporary working directory. No original submission path is passed.
        with open("input.pdf", "rb") as source:
            reader = PdfReader(source)
            if reader.is_encrypted or len(reader.pages) > MAX_PDF_PAGES:
                return LIMIT_ERROR
            pages = []
            total = 0
            for index, page in enumerate(reader.pages, 1):
                text = page.extract_text() or ""
                total += len(text.encode("utf-8"))
                if total > MAX_PDF_TEXT_BYTES:
                    return LIMIT_ERROR
                if text.strip():
                    pages.append([index, text.strip()])
        result = json.dumps(pages, ensure_ascii=True).encode("ascii")
        if len(result) > MAX_RESULT_BYTES:
            return LIMIT_ERROR
        sys.stdout.buffer.write(result)
        sys.stdout.buffer.flush()
        return 0
    except MemoryError:
        return LIMIT_ERROR
    except Exception:
        # Reject malformed or unsupported PDFs without exposing document data or
        # parser internals. The parent records a manual-review result.
        return PARSE_ERROR


if __name__ == "__main__":
    raise SystemExit(main())
