"""Structural checks on common BibTeX and RIS exports. No source lookup."""
import re
from collections import Counter

_FIELDS = ("title", "author", "year")
_MAX_DETAILS = 10
_RIS_FIELDS = {"TI": "title", "T1": "title", "AU": "author", "A1": "author",
               "PY": "year", "Y1": "year"}


def _ris(text):
    fields = None
    for line in text.splitlines():
        if not line.strip():
            continue
        if line[0].isspace() and fields:
            # An indented continuation belongs to the preceding field.
            fields[-1] = (fields[-1][0], True)
            continue
        match = re.fullmatch(r"([A-Z][A-Z0-9])\s+-\s*(.*)", line)
        if not match:
            raise ValueError("Invalid RIS line")
        tag, value = match.groups()
        if tag == "TY":
            if fields is not None or not value:
                raise ValueError("Invalid RIS record start")
            fields = []
        elif fields is None:
            raise ValueError("Missing TY")
        elif tag == "ER":
            if value:
                raise ValueError("Invalid RIS record end")
            yield fields
            fields = None
        else:
            fields.append((_RIS_FIELDS.get(tag), bool(value)))
    if fields is not None:
        raise ValueError("Missing ER")


_SPACE = re.compile(r"(?:\s+|%[^\n]*)*")
_ENTRY = re.compile(r"@([a-zA-Z]+)\s*([({])\s*[^,\s{}()]+\s*,")
_FIELD = re.compile(r"([a-zA-Z][\w.-]*)\s*=\s*")
_NUMBER = re.compile(r"\d+")


def _value(text, start):
    """Consume one literal, including nested braces and escaped delimiters."""
    number = _NUMBER.match(text, start)
    if number:
        return number.end(), True
    if start == len(text) or text[start] not in '{"':
        raise ValueError("Expected a literal field value")
    closing = '}' if text[start] == '{' else '"'
    depth = 0
    pos = start + 1
    while pos < len(text):
        char = text[pos]
        if char == '\\':
            pos += 2
            continue
        if char == closing and depth == 0:
            return pos + 1, bool(text[start + 1:pos].strip(" \t\r\n{}"))
        if char == '{':
            depth += 1
        elif char == '}':
            if not depth:
                raise ValueError("Unbalanced braces")
            depth -= 1
        pos += 1
    raise ValueError("Unterminated field")


def _bibtex(text):
    pos = _SPACE.match(text).end()
    while pos < len(text):
        entry = _ENTRY.match(text, pos)
        if not entry or entry[1].lower() in {"comment", "preamble", "string"}:
            raise ValueError("Expected a bibliography entry")
        closing = "}" if entry[2] == "{" else ")"
        pos = _SPACE.match(text, entry.end()).end()
        fields = []
        while not text.startswith(closing, pos):
            field = _FIELD.match(text, pos)
            if not field:
                raise ValueError("Expected a field assignment")
            pos, populated = _value(text, field.end())
            fields.append((field[1].lower(), populated))
            pos = _SPACE.match(text, pos).end()
            if text.startswith(",", pos):
                pos = _SPACE.match(text, pos + 1).end()
            elif not text.startswith(closing, pos):
                raise ValueError("Expected a separator")
        yield fields
        pos = _SPACE.match(text, pos + 1).end()


def check_bibliography(text, suffix):
    """Return a status and bounded diagnostics, without copying reference values."""
    parser = {".bib": _bibtex, ".ris": _ris}.get(suffix.lower())
    if not parser:
        return "human_review", "Expected a .bib or .ris export."
    records = problems = 0
    details = []
    has_duplicates = False
    try:
        for records, fields in enumerate(parser(text), 1):
            counts = Counter(name for name, _ in fields)
            missing = [key for key in _FIELDS if (key, True) not in fields]
            # RIS lists each author separately. BibTeX uses one author field.
            singletons = ("title", "year") if parser is _ris else _FIELDS
            duplicates = [key for key in singletons if counts[key] > 1]
            issues = []
            if missing:
                issues.append("missing " + ", ".join(missing))
            if duplicates:
                has_duplicates = True
                issues.append("duplicate " + ", ".join(duplicates))
            if issues:
                problems += 1
                if problems <= _MAX_DETAILS:
                    details.append(f"Record {records}: " + " and ".join(issues) + ".")
    except ValueError:
        return "human_review", f"Malformed or unsupported export near record {records + 1}."
    if not records:
        return "missing", "No reference records supplied."
    if problems > len(details):
        details.append(f"{problems - len(details)} further records have issues.")
    summary = f"Checked title, author and year in {records} record{'s' if records != 1 else ''}."
    if not problems:
        return "confirmed", summary
    return ("inconsistent" if has_duplicates else "missing"), " ".join([summary, *details])
