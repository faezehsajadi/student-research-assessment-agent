"""Bounded, read-only access to an explicitly selected submission folder."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path, PurePosixPath

MAX_FILE = 20 * 1024 * 1024
MAX_TEXT = 2 * 1024 * 1024

class InputError(ValueError):
    pass

def safe_file(root: Path, relative: str) -> Path:
    if not isinstance(relative, str) or not relative or "\\" in relative or ":" in relative:
        raise InputError("Expected a portable relative path")
    rel = PurePosixPath(relative)
    if rel.is_absolute() or ".." in rel.parts or "." in rel.parts:
        raise InputError("Unsafe relative path")
    root = root.resolve(strict=True)
    if not root.is_dir():
        raise InputError("Submission root must be a directory")
    p = root
    for part in rel.parts:
        p = p / part
        if p.is_symlink():
            raise InputError("Symbolic links are not accepted")
    if not p.exists():
        raise FileNotFoundError(relative)
    if not p.is_file() or not p.resolve().is_relative_to(root):
        raise InputError("Not a regular file within the submission")
    if p.stat().st_size > MAX_FILE:
        raise InputError("File exceeds the 20 MiB review limit")
    return p

def read_text(root: Path, path: str) -> str:
    p = safe_file(root, path)
    if p.stat().st_size > MAX_TEXT:
        raise InputError("Text file exceeds the 2 MiB parsing limit")
    return p.read_text(encoding="utf-8-sig")

def read_json(root: Path, path: str) -> dict:
    obj = json.loads(read_text(root, path))
    if not isinstance(obj, dict):
        raise InputError("JSON must contain an object")
    return obj

def fingerprint(root: Path, path: str) -> dict:
    p = safe_file(root, path)
    digest = hashlib.sha256()
    with p.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return {"file": path, "bytes": p.stat().st_size, "sha256": digest.hexdigest()}
