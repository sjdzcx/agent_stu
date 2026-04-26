from __future__ import annotations

import tempfile
from pathlib import Path
from typing import Any
from urllib.parse import urlparse
from xml.etree import ElementTree as ET

from docx import Document
from pypdf import PdfReader
from pptx import Presentation
from PIL import Image

from .common import (
    clamp_text,
    fetch_url,
    html_to_text,
    path_metadata,
    probe_video,
    read_text_file,
    safe_root,
)


def read_webpage(url: str) -> dict:
    response = fetch_url(url, timeout=30)
    content_type = response.headers.get("content-type", "")
    if "pdf" in content_type.lower() or url.lower().endswith(".pdf"):
        return read_document(url=url)
    page = html_to_text(response.text, base_url=url)
    return {"ok": True, "url": url, "content_type": content_type, "page": page}


def _read_pdf(path: Path) -> dict:
    reader = PdfReader(str(path))
    pages = []
    for idx, page in enumerate(reader.pages):
        try:
            text = page.extract_text() or ""
        except Exception:
            text = ""
        pages.append({"page": idx + 1, "text": clamp_text(text, 8_000)})
    return {"page_count": len(reader.pages), "pages": pages}


def _read_docx(path: Path) -> dict:
    doc = Document(str(path))
    paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
    tables = []
    for table in doc.tables[:8]:
        rows = []
        for row in table.rows[:20]:
            rows.append([cell.text.strip() for cell in row.cells[:20]])
        tables.append(rows)
    return {"paragraphs": paragraphs, "tables": tables}


def _read_pptx(path: Path) -> dict:
    prs = Presentation(str(path))
    slides = []
    for idx, slide in enumerate(prs.slides):
        parts = []
        for shape in slide.shapes:
            text = getattr(shape, "text", "")
            if text:
                parts.append(text)
        slides.append({"slide": idx + 1, "text": clamp_text("\n".join(parts), 6_000)})
    return {"slide_count": len(prs.slides), "slides": slides}


def read_document(path: str | None = None, url: str | None = None) -> dict:
    if not path and not url:
        return {"ok": False, "error": "Provide path or url"}
    if url:
        response = fetch_url(url, timeout=30)
        suffix = Path(urlparse(url).path).suffix.lower()
        tmp_suffix = suffix if suffix else ".bin"
        with tempfile.NamedTemporaryFile(delete=False, suffix=tmp_suffix) as fh:
            fh.write(response.content)
            path = fh.name

    p = safe_root(path, Path(path))
    suffix = p.suffix.lower()
    if suffix == ".pdf":
        data = _read_pdf(p)
    elif suffix == ".docx":
        data = _read_docx(p)
    elif suffix == ".pptx":
        data = _read_pptx(p)
    elif suffix in {".txt", ".md", ".csv", ".log", ".json", ".yaml", ".yml", ".html", ".htm"}:
        data = {"text": read_text_file(p)}
    else:
        return {"ok": False, "error": f"Unsupported document type: {suffix}"}
    return {"ok": True, "data": {**path_metadata(p), **data}}


def parse_image(path: str) -> dict:
    p = safe_root(path, Path(path))
    with Image.open(p) as img:
        info = {
            "format": img.format,
            "mode": img.mode,
            "size": {"width": img.width, "height": img.height},
            "metadata": dict(img.info),
        }
    return {"ok": True, "data": {**path_metadata(p), **info}}


def parse_video(path: str) -> dict:
    p = safe_root(path, Path(path))
    return {"ok": True, "data": {**path_metadata(p), "probe": probe_video(p)}}
