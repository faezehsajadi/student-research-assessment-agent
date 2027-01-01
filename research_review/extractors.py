"""Extract text with source locations; never run documents or macros."""
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
import re
import xml.etree.ElementTree as ET
import zipfile
from .intake import safe_file, read_text, InputError, MAX_TEXT

@dataclass(frozen=True)
class Excerpt:
    location: str
    text: str
    heading_level: int | None = None

WORD = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
DRAW = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
WORD_SEPARATORS = {WORD + "tab": "\t", WORD + "ptab": "\t", WORD + "br": "\n", WORD + "cr": "\n"}

def _xml(z: zipfile.ZipFile, name: str):
    info = z.getinfo(name)
    if info.file_size > MAX_TEXT:
        raise InputError("Document XML exceeds the parsing limit")
    raw = z.read(info)
    if b"<!DOCTYPE" in raw.upper() or b"<!ENTITY" in raw.upper():
        raise InputError("DTD/entity definitions are not permitted")
    return ET.fromstring(raw)

def _heading_levels(z: zipfile.ZipFile) -> dict[str, int]:
    """Map document-local paragraph style IDs to explicitly named Word headings."""
    if "word/styles.xml" not in z.namelist():
        return {}
    levels = {}
    seen = set()
    for style in _xml(z, "word/styles.xml").findall(WORD + "style"):
        key = style.get(WORD + "styleId")
        if not key:
            continue
        if key in seen:
            levels.pop(key, None)  # An ambiguous definition cannot establish the level.
            continue
        seen.add(key)
        if style.get(WORD + "type") != "paragraph":
            continue
        name = style.find(WORD + "name")
        if name is not None:
            match = re.fullmatch(r"heading ([1-9])", name.get(WORD + "val", "").casefold())
            if match:
                levels[key] = int(match[1])
    return levels

def extract(root: Path, path: str, *, heading_styles: bool = False) -> list[Excerpt]:
    p = safe_file(root, path)
    ext = p.suffix.lower()
    if ext in {".md", ".txt", ".ris", ".bib"}:
        return [Excerpt(f"{path}:line {i}", line.strip())
                for i, line in enumerate(read_text(root, path).splitlines(), 1) if line.strip()]
    if ext == ".docx":
        with zipfile.ZipFile(p) as z:
            doc = _xml(z, "word/document.xml")
            levels = _heading_levels(z) if heading_styles else {}
            out = []
            for i, para in enumerate(doc.iter(WORD + "p"), 1):
                # Run boundaries add no text, but explicit tabs and breaks separate fragments.
                text = "".join(
                    (n.text or "") if n.tag == WORD + "t" else WORD_SEPARATORS.get(n.tag, "")
                    for n in para.iter()
                ).strip()
                if text:
                    style = para.find(f"{WORD}pPr/{WORD}pStyle")
                    key = style.get(WORD + "val", "") if style is not None else ""
                    out.append(Excerpt(f"{path}:paragraph {i}", text, levels.get(key)))
            return out
    if ext == ".pptx":
        out = []
        with zipfile.ZipFile(p) as z:
            names = [(int(m.group(1)), n) for n in z.namelist()
                     if (m := re.fullmatch(r"ppt/slides/slide(\d+)\.xml", n))]
            if len(names) > 100 or sum(z.getinfo(name).file_size for _, name in names) > 10 * MAX_TEXT:
                raise InputError("Presentation exceeds parsing budget")
            for i, name in sorted(names):
                text = "\n".join(n.text or "" for n in _xml(z, name).iter(DRAW + "t")).strip()
                if text:
                    out.append(Excerpt(f"{path}:slide file {i}", text))
        return out
    if ext == ".pdf":
        try:
            from pypdf import PdfReader
        except ImportError as exc:
            raise InputError("Optional PDF support is not installed (install pypdf)") from exc
        reader = PdfReader(p)
        if reader.is_encrypted or len(reader.pages) > 100:
            raise InputError("Encrypted PDF or more than 100 pages; manual review required")
        out = []
        for i, page in enumerate(reader.pages, 1):
            text = page.extract_text() or ""
            if len(text.encode("utf-8")) > MAX_TEXT:
                raise InputError("Page exceeds text extraction budget")
            if text.strip():
                out.append(Excerpt(f"{path}:page {i}", text.strip()))
        return out
    raise InputError("Unsupported extraction format; manual review required")
