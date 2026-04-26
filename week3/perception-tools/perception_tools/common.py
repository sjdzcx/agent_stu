from __future__ import annotations

import datetime as dt
import json
import mimetypes
import os
import re
import subprocess
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Iterator
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from .config import MAX_FILE_BYTES, MAX_SNIPPET_CHARS, MAX_TEXT_CHARS


TEXT_EXTENSIONS = {
    ".txt",
    ".md",
    ".rst",
    ".py",
    ".js",
    ".ts",
    ".json",
    ".yaml",
    ".yml",
    ".csv",
    ".log",
    ".html",
    ".htm",
    ".xml",
}


@dataclass
class ExtractedText:
    text: str
    source: str
    metadata: dict


def clamp_text(text: str, limit: int = MAX_TEXT_CHARS) -> str:
    text = re.sub(r"\r\n?", "\n", text)
    return text[:limit] if len(text) > limit else text


def excerpt(text: str, pattern: str, window: int = 120) -> str:
    match = re.search(pattern, text, re.IGNORECASE | re.MULTILINE)
    if not match:
        return text[:MAX_SNIPPET_CHARS]
    start = max(0, match.start() - window)
    end = min(len(text), match.end() + window)
    return text[start:end].strip()


def is_text_file(path: Path) -> bool:
    return path.suffix.lower() in TEXT_EXTENSIONS


def safe_filename(name: str, default: str = "download") -> str:
    name = re.sub(r"[^\w.\-]+", "_", name.strip())[:120]
    return name or default


def download_url(url: str, dest_dir: Path, filename: str | None = None, timeout: int = 30) -> dict:
    dest_dir.mkdir(parents=True, exist_ok=True)
    response = requests.get(url, stream=True, timeout=timeout, headers={"User-Agent": "Mozilla/5.0"})
    response.raise_for_status()

    if not filename:
        parsed = urlparse(url)
        filename = safe_filename(Path(parsed.path).name or "download")
    target = dest_dir / filename
    if target.exists() and target.is_dir():
        raise IsADirectoryError(target)

    total = 0
    with target.open("wb") as fh:
        for chunk in response.iter_content(chunk_size=8192):
            if not chunk:
                continue
            total += len(chunk)
            fh.write(chunk)

    return {
        "url": url,
        "path": str(target),
        "bytes": total,
        "content_type": response.headers.get("content-type"),
    }


def fetch_url(url: str, timeout: int = 30) -> requests.Response:
    response = requests.get(url, timeout=timeout, headers={"User-Agent": "Mozilla/5.0"})
    response.raise_for_status()
    return response


def html_to_text(html: str, base_url: str | None = None) -> dict:
    soup = BeautifulSoup(html, "lxml")
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()

    title = soup.title.get_text(" ", strip=True) if soup.title else ""
    headings = []
    for selector in ("h1", "h2", "h3"):
        headings.extend([node.get_text(" ", strip=True) for node in soup.select(selector)[:8]])
    text = soup.get_text("\n", strip=True)
    text = re.sub(r"\n{3,}", "\n\n", text)
    links = []
    for a in soup.select("a[href]")[:60]:
        href = a.get("href", "")
        links.append({
            "text": a.get_text(" ", strip=True),
            "url": urljoin(base_url, href) if base_url else href,
        })
    return {
        "title": title,
        "headings": [h for h in headings if h],
        "text": clamp_text(text),
        "links": links,
    }


def summarize_text(text: str, max_sentences: int = 5) -> str:
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        return ""
    sentences = re.split(r"(?<=[.!?。！？])\s+", text)
    if len(sentences) <= max_sentences:
        return text

    words = re.findall(r"[A-Za-z0-9\u4e00-\u9fff]+", text.lower())
    freq = Counter(w for w in words if len(w) > 1)
    scored = []
    for idx, sentence in enumerate(sentences):
        tokens = re.findall(r"[A-Za-z0-9\u4e00-\u9fff]+", sentence.lower())
        if not tokens:
            continue
        score = sum(freq.get(tok, 0) for tok in tokens) / len(tokens)
        scored.append((score, idx, sentence.strip()))

    chosen = sorted(scored, reverse=True)[:max_sentences]
    chosen = sorted(chosen, key=lambda item: item[1])
    return " ".join(sentence for _, _, sentence in chosen)


def read_text_file(path: Path, limit: int = MAX_TEXT_CHARS) -> str:
    for encoding in ("utf-8", "utf-8-sig", "gb18030", "latin-1"):
        try:
            return clamp_text(path.read_text(encoding=encoding, errors="ignore"), limit)
        except UnicodeDecodeError:
            continue
    return clamp_text(path.read_text(errors="ignore"), limit)


def path_metadata(path: Path) -> dict:
    stat = path.stat()
    return {
        "path": str(path),
        "name": path.name,
        "suffix": path.suffix.lower(),
        "size_bytes": stat.st_size,
        "modified_at": dt.datetime.fromtimestamp(stat.st_mtime).isoformat(),
    }


def safe_root(path: str | Path, fallback: Path) -> Path:
    candidate = Path(path).expanduser().resolve() if path else fallback
    return candidate


def walk_files(root: Path) -> Iterator[Path]:
    for path in root.rglob("*"):
        if path.is_file():
            yield path


def load_json_from_response(response: requests.Response) -> dict | list:
    try:
        return response.json()
    except Exception:
        return json.loads(response.text)


def detect_mime(path: Path) -> str | None:
    mime, _ = mimetypes.guess_type(str(path))
    return mime


def probe_video(path: Path) -> dict:
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-show_entries",
        "format=duration:stream=index,codec_type,width,height,r_frame_rate",
        "-of",
        "json",
        str(path),
    ]
    try:
        completed = subprocess.run(cmd, capture_output=True, text=True, check=True)
    except FileNotFoundError:
        return {"available": False, "reason": "ffprobe not installed"}
    except subprocess.CalledProcessError as exc:
        return {"available": False, "reason": exc.stderr.strip() or "ffprobe failed"}
    try:
        return {"available": True, "data": json.loads(completed.stdout)}
    except json.JSONDecodeError:
        return {"available": False, "reason": "invalid ffprobe output"}

