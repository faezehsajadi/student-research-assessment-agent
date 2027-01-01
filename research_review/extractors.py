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

WORD = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
DRAW = "{http://schemas.openxmlformats.org/drawingml/2006/main}"

def _xml(z: zipfile.ZipFile, name: str):
    info = z.getinfo(name)
    if info.file_size > MAX_TEXT:
        raise InputError("Document XML exceeds the parsing limit")
    raw = z.read(info)
    if b"<!DOCTYPE" in raw.upper() or b"<!ENTITY" in raw.upper():
        raise InputError("DTD/entity definitions are not permitted")
    return ET.fromstring(raw)

def extract(root: Path, path: str) -> list[Excerpt]:
    p = safe_file(root, path)
    ext = p.suffix.lower()
    if ext in {".md", ".txt", ".ris", ".bib"}:
        return [Excerpt(f"{path}:line {i}", line.strip())
                for i, line in enumerate(read_text(root, path).splitlines(), 1) if line.strip()]
    if ext == ".docx":
        with zipfile.ZipFile(p) as z:
            doc = _xml(z, "word/document.xml")
            return [Excerpt(f"{path}:paragraph {i}", text)
                    for i, para in enumerate(doc.iter(WORD + "p"), 1)
                    if (text := "".join(n.text or "" for n in para.iter(WORD + "t")).strip())]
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
        from .pdf_extract import extract_pdf
        return [Excerpt(f"{path}:page {index}", text)
                for index, text in extract_pdf(p)]
    raise InputError("Unsupported extraction format; manual review required")
