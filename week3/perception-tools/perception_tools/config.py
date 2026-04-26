from __future__ import annotations

import os
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[1]
DEFAULT_KB_ROOT = Path(os.getenv("PERCEPTION_KB_ROOT", BASE_DIR / "knowledge_base")).resolve()
DEFAULT_DOWNLOAD_DIR = Path(os.getenv("PERCEPTION_DOWNLOAD_DIR", BASE_DIR / "downloads")).resolve()
DEFAULT_FILE_ROOT = Path(os.getenv("PERCEPTION_FILE_ROOT", BASE_DIR)).resolve()
MAX_FILE_BYTES = int(os.getenv("PERCEPTION_MAX_FILE_BYTES", str(5 * 1024 * 1024)))
MAX_TEXT_CHARS = int(os.getenv("PERCEPTION_MAX_TEXT_CHARS", str(60_000)))
MAX_SEARCH_RESULTS = int(os.getenv("PERCEPTION_MAX_SEARCH_RESULTS", "10"))
MAX_WEB_RESULTS = int(os.getenv("PERCEPTION_MAX_WEB_RESULTS", "10"))
MAX_SNIPPET_CHARS = int(os.getenv("PERCEPTION_MAX_SNIPPET_CHARS", "320"))

