from __future__ import annotations

import re
from pathlib import Path
from typing import Any
from urllib.parse import quote_plus

import requests
from bs4 import BeautifulSoup

from .common import (
    clamp_text,
    download_url,
    excerpt,
    fetch_url,
    html_to_text,
    is_text_file,
    path_metadata,
    read_text_file,
    safe_root,
    walk_files,
)
from .multimodal_tools import read_document
from .config import DEFAULT_DOWNLOAD_DIR, DEFAULT_KB_ROOT, MAX_SEARCH_RESULTS, MAX_WEB_RESULTS


def search_knowledge_base(query: str, root_dir: str | None = None, max_results: int = MAX_SEARCH_RESULTS) -> dict:
    root = safe_root(root_dir, DEFAULT_KB_ROOT)
    if not root.exists():
        return {"ok": False, "error": f"Knowledge base root not found: {root}"}

    query_l = query.lower().strip()
    scored = []
    for path in walk_files(root):
        if path.stat().st_size > 5 * 1024 * 1024:
            continue
        try:
            if is_text_file(path):
                text = read_text_file(path, limit=40_000)
            elif path.suffix.lower() in {".pdf", ".docx", ".pptx"}:
                extracted = read_document(path=str(path))
                if not extracted.get("ok"):
                    continue
                payload = extracted.get("data", {})
                text_parts = []
                if "text" in payload:
                    text_parts.append(payload["text"])
                for page in payload.get("pages", []):
                    text_parts.append(page.get("text", ""))
                for paragraph in payload.get("paragraphs", []):
                    text_parts.append(paragraph)
                for slide in payload.get("slides", []):
                    text_parts.append(slide.get("text", ""))
                text = "\n".join(text_parts)
            else:
                continue
        except Exception:
            continue
        hay = text.lower()
        if query_l in hay:
            score = hay.count(query_l)
            scored.append((score, path, excerpt(text, re.escape(query))))

    results = []
    for score, path, snippet in sorted(scored, key=lambda item: item[0], reverse=True)[:max_results]:
        results.append({**path_metadata(path), "score": score, "snippet": snippet})
    return {"ok": True, "query": query, "root_dir": str(root), "count": len(results), "results": results}


def web_search(query: str, max_results: int = MAX_WEB_RESULTS) -> dict:
    results = []
    for url in (
        f"https://duckduckgo.com/html/?q={quote_plus(query)}",
        f"https://lite.duckduckgo.com/lite/?q={quote_plus(query)}",
    ):
        try:
            response = fetch_url(url, timeout=20)
            soup = BeautifulSoup(response.text, "lxml")
            candidates = soup.select(".result") or soup.select("tr")
            for item in candidates[: max_results * 3]:
                title_node = item.select_one(".result__title a") or item.select_one("a.result__a") or item.select_one("a")
                snippet_node = item.select_one(".result__snippet") or item.select_one(".snippet")
                if not title_node:
                    continue
                href = title_node.get("href", "")
                if href.startswith("//"):
                    href = "https:" + href
                title = title_node.get_text(" ", strip=True)
                snippet = snippet_node.get_text(" ", strip=True) if snippet_node else ""
                if not title or not href:
                    continue
                results.append({"title": title, "url": href, "snippet": clamp_text(snippet, 240)})
                if len(results) >= max_results:
                    break
        except Exception:
            continue
        if results:
            break
    return {"ok": True, "query": query, "count": len(results), "results": results}


def file_download(url: str, filename: str | None = None, download_dir: str | None = None) -> dict:
    dest = safe_root(download_dir, DEFAULT_DOWNLOAD_DIR)
    return {"ok": True, "data": download_url(url, dest, filename=filename)}
