from __future__ import annotations

import re
from pathlib import Path

from .common import clamp_text, excerpt, is_text_file, path_metadata, read_text_file, safe_root, summarize_text, walk_files
from .config import DEFAULT_FILE_ROOT, MAX_SEARCH_RESULTS
from .multimodal_tools import read_document


def read_file(path: str) -> dict:
    p = safe_root(path, DEFAULT_FILE_ROOT)
    if not p.exists():
        return {"ok": False, "error": f"File not found: {p}"}
    if p.suffix.lower() in {".pdf", ".docx", ".pptx"}:
        return read_document(path=str(p))
    if not is_text_file(p):
        return {"ok": False, "error": f"Unsupported file type: {p.suffix}"}
    return {"ok": True, "data": {**path_metadata(p), "text": read_text_file(p)}}


def grep_files(pattern: str, root_dir: str | None = None, ignore_case: bool = True, max_results: int = MAX_SEARCH_RESULTS) -> dict:
    root = safe_root(root_dir, DEFAULT_FILE_ROOT)
    if not root.exists():
        return {"ok": False, "error": f"Root not found: {root}"}
    flags = re.IGNORECASE if ignore_case else 0
    regex = re.compile(pattern, flags)
    results = []
    for path in walk_files(root):
        if path.stat().st_size > 5 * 1024 * 1024:
            continue
        if not is_text_file(path):
            continue
        try:
            text = read_text_file(path, limit=50_000)
        except Exception:
            continue
        for idx, line in enumerate(text.splitlines(), start=1):
            if regex.search(line):
                results.append({"path": str(path), "line": idx, "snippet": clamp_text(line, 240)})
                if len(results) >= max_results:
                    return {"ok": True, "root_dir": str(root), "pattern": pattern, "count": len(results), "results": results}
    return {"ok": True, "root_dir": str(root), "pattern": pattern, "count": len(results), "results": results}


def summarize_long_text(text: str | None = None, path: str | None = None) -> dict:
    if not text and not path:
        return {"ok": False, "error": "Provide text or path"}
    if path:
        p = safe_root(path, DEFAULT_FILE_ROOT)
        text = read_text_file(p)
    summary = summarize_text(text or "")
    return {"ok": True, "summary": summary, "input_chars": len(text or ""), "summary_chars": len(summary)}

