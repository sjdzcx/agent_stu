from __future__ import annotations

import os

import requests


def google_calendar_query(calendar_id: str | None = None, time_min: str | None = None, time_max: str | None = None, max_results: int = 10) -> dict:
    token = os.getenv("GOOGLE_CALENDAR_ACCESS_TOKEN") or os.getenv("GOOGLE_OAUTH_ACCESS_TOKEN")
    calendar_id = calendar_id or os.getenv("GOOGLE_CALENDAR_ID")
    if not token:
        return {"ok": False, "error": "Missing GOOGLE_CALENDAR_ACCESS_TOKEN or GOOGLE_OAUTH_ACCESS_TOKEN"}
    if not calendar_id:
        return {"ok": False, "error": "Missing GOOGLE_CALENDAR_ID"}

    params = {"maxResults": max_results, "singleEvents": True, "orderBy": "startTime"}
    if time_min:
        params["timeMin"] = time_min
    if time_max:
        params["timeMax"] = time_max
    response = requests.get(
        f"https://www.googleapis.com/calendar/v3/calendars/{calendar_id}/events",
        params=params,
        timeout=30,
        headers={"Authorization": f"Bearer {token}", "Accept": "application/json"},
    )
    response.raise_for_status()
    return {"ok": True, "calendar_id": calendar_id, "events": response.json().get("items", [])}


def notion_search(query: str | None = None, page_size: int = 10) -> dict:
    token = os.getenv("NOTION_TOKEN")
    if not token:
        return {"ok": False, "error": "Missing NOTION_TOKEN"}
    payload = {"page_size": page_size}
    if query:
        payload["query"] = query
    response = requests.post(
        "https://api.notion.com/v1/search",
        json=payload,
        timeout=30,
        headers={
            "Authorization": f"Bearer {token}",
            "Notion-Version": os.getenv("NOTION_VERSION", "2022-06-28"),
            "Content-Type": "application/json",
        },
    )
    response.raise_for_status()
    return {"ok": True, "results": response.json().get("results", [])}

