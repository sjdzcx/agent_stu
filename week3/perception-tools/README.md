# week3/perception-tools

MCP server for perception and retrieval tools.

## Run

Remote HTTP server:

```bash
$env:PERCEPTION_TRANSPORT="streamable-http"
$env:PERCEPTION_HOST="0.0.0.0"
$env:PERCEPTION_PORT="8500"
python week3/perception-tools/server.py
```

Local stdio server:

```bash
$env:PERCEPTION_TRANSPORT="stdio"
python week3/perception-tools/server.py
```

For VS Code remote access, use an `http` MCP server entry that points to:

```text
http://127.0.0.1:8500/mcp
```

If port `8500` is already in use or blocked, change `PERCEPTION_PORT` to another free port outside Windows excluded ranges.

If you bind `PERCEPTION_HOST=0.0.0.0`, replace `127.0.0.1` with the server's reachable IP or hostname.

## Tool groups

- Search: `knowledge_base_search`, `network_search`, `download_file`
- Multimodal: `read_webpage`, `read_document`, `parse_image`, `parse_video`
- Filesystem: `read_file`, `grep_files`, `summarize_text`
- Public data: `weather`, `stock_quote`, `convert_currency`, `wiki_search`, `arxiv_search`, `wayback_search`
- Private data: `google_calendar_events`, `notion_search`

## Optional env vars

- `PERCEPTION_TRANSPORT`
- `PERCEPTION_HOST`
- `PERCEPTION_PORT`
- `PERCEPTION_KB_ROOT`
- `PERCEPTION_DOWNLOAD_DIR`
- `PERCEPTION_FILE_ROOT`
- `GOOGLE_CALENDAR_ACCESS_TOKEN`
- `GOOGLE_CALENDAR_ID`
- `NOTION_TOKEN`
- `NOTION_VERSION`
