from __future__ import annotations

import os
import sys
from pathlib import Path

if __package__ in {None, ""}:
    package_root = Path(__file__).resolve().parents[1]
    if str(package_root) not in sys.path:
        sys.path.insert(0, str(package_root))

from mcp.server.fastmcp import FastMCP

from perception_tools.filesystem_tools import grep_files as grep_files_impl
from perception_tools.filesystem_tools import read_file as read_file_impl
from perception_tools.filesystem_tools import summarize_long_text as summarize_long_text_impl
from perception_tools.multimodal_tools import parse_image as parse_image_impl
from perception_tools.multimodal_tools import parse_video as parse_video_impl
from perception_tools.multimodal_tools import read_document as read_document_impl
from perception_tools.multimodal_tools import read_webpage as read_webpage_impl
from perception_tools.private_data_tools import google_calendar_query as google_calendar_query_impl
from perception_tools.private_data_tools import notion_search as notion_search_impl
from perception_tools.public_data_tools import arxiv_search as arxiv_search_impl
from perception_tools.public_data_tools import currency_convert as currency_convert_impl
from perception_tools.public_data_tools import stock_price as stock_price_impl
from perception_tools.public_data_tools import wayback_search as wayback_search_impl
from perception_tools.public_data_tools import weather_lookup as weather_lookup_impl
from perception_tools.public_data_tools import wiki_search as wiki_search_impl
from perception_tools.search_tools import file_download, search_knowledge_base, web_search


mcp = FastMCP(
    "week3-perception-tools",
    instructions="A grouped MCP server for perception, search, file, public data, and private data tools.",
    stateless_http=True,
    json_response=True,
)
mcp.settings.host = os.getenv("PERCEPTION_HOST", "0.0.0.0")
mcp.settings.port = int(os.getenv("PERCEPTION_PORT", "8500"))
mcp.settings.streamable_http_path = os.getenv("PERCEPTION_HTTP_PATH", "/mcp")


@mcp.tool()
def knowledge_base_search(query: str, root_dir: str | None = None, max_results: int = 10) -> dict:
    """Search local knowledge-base content for a query.

    When to use:
    - You need to find relevant notes, docs, or exported knowledge-base files in a local folder.
    - You want ranked snippets from multiple local documents.

    When NOT to use:
    - The target is the public web; use `network_search`.
    - You already know the exact file path; use `read_file` instead.

    Example:
    - query="perception tools", root_dir="F:/kb"

    Returns:
    - JSON object with `ok`, `query`, `root_dir`, `count`, and `results[]`.

    Cost/performance:
    - Scans files recursively and can be slow on large folders.
    - Best for small to medium local corpora.
    """
    return search_knowledge_base(query=query, root_dir=root_dir, max_results=max_results)


@mcp.tool()
def network_search(query: str, max_results: int = 10) -> dict:
    """Search the public web for a query.

    When to use:
    - You need fresh or public information from the web.
    - You want a quick list of candidate pages before opening one.

    When NOT to use:
    - You need a precise page extraction; use `read_webpage`.
    - You need local files; use `knowledge_base_search` or `grep_files`.

    Example:
    - query="MCP FastMCP docs"

    Returns:
    - JSON object with `ok`, `query`, `count`, and `results[]` containing title/url/snippet.

    Cost/performance:
    - Depends on external search pages and may fail if a source blocks scraping.
    """
    return web_search(query=query, max_results=max_results)


@mcp.tool()
def download_file(url: str, filename: str | None = None, download_dir: str | None = None) -> dict:
    """Download a remote file to local disk.

    When to use:
    - You have a direct file URL and want to persist it locally.
    - You need the file before passing it to `read_document` or `read_file`.

    When NOT to use:
    - You only need to inspect the page content; use `read_webpage`.
    - The content is not a direct file download.

    Example:
    - url="https://example.com/report.pdf", filename="report.pdf"

    Returns:
    - JSON object with `ok` and `data` containing local `path`, `bytes`, and `content_type`.

    Cost/performance:
    - Network-bound; large files may take time and disk space.
    """
    return file_download(url=url, filename=filename, download_dir=download_dir)


@mcp.tool()
def read_webpage(url: str) -> dict:
    """Fetch and extract a web page into readable text.

    When to use:
    - You need the title, headings, body text, and links from an HTML page.
    - You want structured page extraction instead of raw HTML.

    When NOT to use:
    - The URL is a local file path; use `read_file`.
    - The content is a PDF/DOCX/PPTX file; use `read_document`.

    Example:
    - url="https://example.com/article"

    Returns:
    - JSON object with `ok`, `url`, `content_type`, and `page` containing title/headings/text/links.

    Cost/performance:
    - One network request plus HTML parsing; usually fast.
    """
    return read_webpage_impl(url=url)


@mcp.tool()
def read_document(path: str | None = None, url: str | None = None) -> dict:
    """Read a document from local path or remote URL.

    When to use:
    - You need text extraction from PDF, DOCX, PPTX, or plain-text documents.
    - You want page/slide/paragraph-level content for downstream summarization.

    When NOT to use:
    - The target is a regular HTML webpage; use `read_webpage`.
    - You only want to download a remote file; use `download_file`.

    Example:
    - path="F:/docs/spec.pdf"
    - url="https://example.com/spec.pdf"

    Returns:
    - JSON object with `ok` and `data` including file metadata and extracted content.

    Cost/performance:
    - PDF/DOCX/PPTX parsing can be slower than plain text.
    """
    return read_document_impl(path=path, url=url)


@mcp.tool()
def parse_image(path: str) -> dict:
    """Inspect a local image file and return metadata.

    When to use:
    - You need image format, dimensions, and embedded metadata.
    - You want a lightweight image check before a vision pipeline.

    When NOT to use:
    - You need semantic understanding of the image contents; this tool only returns metadata.

    Example:
    - path="F:/images/chart.png"

    Returns:
    - JSON object with `ok` and `data` containing file metadata plus image format/mode/size.

    Cost/performance:
    - Very fast; no model inference.
    """
    return parse_image_impl(path=path)


@mcp.tool()
def parse_video(path: str) -> dict:
    """Inspect a local video file and return probe metadata.

    When to use:
    - You need container/stream metadata such as duration, codec, width, and height.
    - You want a lightweight pre-check before deeper video analysis.

    When NOT to use:
    - You need frame-level semantic understanding; this tool is metadata/probe only.

    Example:
    - path="F:/videos/demo.mp4"

    Returns:
    - JSON object with `ok` and `data` containing file metadata and `probe` output.

    Cost/performance:
    - Fast if `ffprobe` is installed; otherwise it returns a clear fallback message.
    """
    return parse_video_impl(path=path)


@mcp.tool()
def read_file(path: str) -> dict:
    """Read a local file from disk.

    When to use:
    - You know the exact file path and need its content.
    - You want text from a supported document type via the filesystem path.

    When NOT to use:
    - You need to search many files; use `grep_files`.
    - You need web content; use `read_webpage`.

    Example:
    - path="F:/project/notes.md"

    Returns:
    - JSON object with `ok` and `data` containing file metadata and text or parsed document content.

    Cost/performance:
    - Usually fast; large files are truncated for safety.
    """
    return read_file_impl(path=path)


@mcp.tool()
def grep_files(pattern: str, root_dir: str | None = None, ignore_case: bool = True, max_results: int = 10) -> dict:
    """Search file contents with a regex pattern.

    When to use:
    - You need to find matching lines across many local files.
    - You want line-level hits rather than whole-file reading.

    When NOT to use:
    - You already know the file path; use `read_file`.
    - You need semantic search over documents; use `knowledge_base_search`.

    Example:
    - pattern="FastMCP", root_dir="F:/Code/Python/agent-ex"

    Returns:
    - JSON object with `ok`, `root_dir`, `pattern`, `count`, and `results[]` containing path/line/snippet.

    Cost/performance:
    - Can be expensive on large trees because it scans files recursively.
    """
    return grep_files_impl(pattern=pattern, root_dir=root_dir, ignore_case=ignore_case, max_results=max_results)


@mcp.tool()
def summarize_text(text: str | None = None, path: str | None = None) -> dict:
    """Summarize a long text or a file.

    When to use:
    - You need a compact summary of a long document, note, or pasted text.
    - You want a quick extractive summary before deeper analysis.

    When NOT to use:
    - You need exact quotations or full fidelity; use `read_file` or `read_document`.

    Example:
    - text="..." or path="F:/docs/long.md"

    Returns:
    - JSON object with `ok`, `summary`, `input_chars`, and `summary_chars`.

    Cost/performance:
    - Lightweight local summarization; no external API call.
    """
    return summarize_long_text_impl(text=text, path=path)


@mcp.tool()
def weather(city: str) -> dict:
    """Look up weather for a city.

    When to use:
    - You need current weather or a location forecast.

    When NOT to use:
    - You need historical weather data; this tool is not built for that.

    Example:
    - city="Shanghai"

    Returns:
    - JSON object with `ok`, resolved location metadata, and weather payload.

    Cost/performance:
    - Requires two public API requests; usually fast.
    """
    return weather_lookup_impl(location=city)


@mcp.tool()
def stock_quote(symbol: str) -> dict:
    """Look up a stock quote by symbol.

    When to use:
    - You need the latest market quote or basic quote metadata.

    When NOT to use:
    - You need historical time series or portfolio analytics.

    Example:
    - symbol="AAPL"

    Returns:
    - JSON object with `ok`, `symbol`, and `results[]` from the quote API.

    Cost/performance:
    - One external request; quick unless the provider throttles.
    """
    return stock_price_impl(symbol=symbol)


@mcp.tool()
def convert_currency(amount: float, from_currency: str, to_currency: str) -> dict:
    """Convert money between currencies.

    When to use:
    - You need a current FX conversion for a specific amount.

    When NOT to use:
    - You need trading or historical FX series.

    Example:
    - amount=100, from_currency="USD", to_currency="CNY"

    Returns:
    - JSON object with `ok` and a provider `result` payload.

    Cost/performance:
    - Single external API call; usually fast.
    """
    return currency_convert_impl(amount=amount, from_currency=from_currency, to_currency=to_currency)


@mcp.tool()
def wiki_search(query: str, limit: int = 5) -> dict:
    """Search Wikipedia for a topic.

    When to use:
    - You need a broad encyclopedia-style lookup or starting point.

    When NOT to use:
    - You need source-backed academic papers; use `arxiv_search`.

    Example:
    - query="Model Context Protocol"

    Returns:
    - JSON object with `ok`, `query`, and `results[]` from Wikipedia search.

    Cost/performance:
    - Lightweight public API call.
    """
    return wiki_search_impl(query=query, limit=limit)


@mcp.tool()
def arxiv_search(query: str, max_results: int = 5) -> dict:
    """Search arXiv for academic papers.

    When to use:
    - You need papers, abstracts, and publication metadata for a topic.

    When NOT to use:
    - You need general web results or news; use `network_search`.

    Example:
    - query="retrieval augmented generation"

    Returns:
    - JSON object with `ok`, `query`, `count`, and `results[]` with paper metadata.

    Cost/performance:
    - Network-bound and usually moderate latency.
    """
    return arxiv_search_impl(query=query, max_results=max_results)


@mcp.tool()
def wayback_search(url: str, limit: int = 5) -> dict:
    """Search archived snapshots in the Wayback Machine.

    When to use:
    - You need historical captures of a specific URL.

    When NOT to use:
    - You need the live current page; use `read_webpage`.

    Example:
    - url="https://example.com"

    Returns:
    - JSON object with `ok`, `url`, `count`, and `results[]` containing archive URLs and timestamps.

    Cost/performance:
    - External archive lookup; latency depends on archive availability.
    """
    return wayback_search_impl(url=url, limit=limit)


@mcp.tool()
def google_calendar_events(calendar_id: str | None = None, time_min: str | None = None, time_max: str | None = None, max_results: int = 10) -> dict:
    """Query Google Calendar events.

    When to use:
    - You need upcoming or filtered calendar events from a connected Google account.

    When NOT to use:
    - You do not have a valid Google token or calendar ID configured.

    Example:
    - calendar_id="primary", time_min="2026-04-26T00:00:00Z"

    Returns:
    - JSON object with `ok`, `calendar_id`, and `events[]`.

    Cost/performance:
    - Requires OAuth token and network access.
    """
    return google_calendar_query_impl(calendar_id=calendar_id, time_min=time_min, time_max=time_max, max_results=max_results)


@mcp.tool()
def notion_search(query: str | None = None, page_size: int = 10) -> dict:
    """Search Notion workspace content.

    When to use:
    - You want to search a Notion knowledge base or workspace pages.

    When NOT to use:
    - You do not have `NOTION_TOKEN` configured.

    Example:
    - query="perception tools"

    Returns:
    - JSON object with `ok` and `results[]` from the Notion search API.

    Cost/performance:
    - Network-bound and depends on Notion API availability.
    """
    return notion_search_impl(query=query, page_size=page_size)


def main() -> None:
    transport = os.getenv("PERCEPTION_TRANSPORT", "streamable-http").strip().lower()
    if transport not in {"stdio", "streamable-http"}:
        raise SystemExit("PERCEPTION_TRANSPORT must be one of: stdio, streamable-http")
    mcp.run(transport=transport)


if __name__ == "__main__":
    main()
