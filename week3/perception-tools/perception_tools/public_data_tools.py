from __future__ import annotations

import datetime as dt
import json
import xml.etree.ElementTree as ET
from urllib.parse import quote_plus

import requests

from .common import load_json_from_response


def weather_lookup(location: str) -> dict:
    geo = requests.get(
        "https://geocoding-api.open-meteo.com/v1/search",
        params={"name": location, "count": 1, "language": "en", "format": "json"},
        timeout=20,
        headers={"User-Agent": "Mozilla/5.0"},
    )
    geo.raise_for_status()
    geo_json = geo.json()
    if not geo_json.get("results"):
        return {"ok": False, "error": f"No geocoding result for {location}"}
    place = geo_json["results"][0]
    weather = requests.get(
        "https://api.open-meteo.com/v1/forecast",
        params={
            "latitude": place["latitude"],
            "longitude": place["longitude"],
            "current": "temperature_2m,weather_code,wind_speed_10m",
            "daily": "temperature_2m_max,temperature_2m_min,precipitation_probability_max",
            "timezone": "auto",
        },
        timeout=20,
        headers={"User-Agent": "Mozilla/5.0"},
    )
    weather.raise_for_status()
    return {"ok": True, "location": place, "weather": weather.json()}


def stock_price(symbol: str) -> dict:
    response = requests.get(
        "https://query1.finance.yahoo.com/v7/finance/quote",
        params={"symbols": symbol},
        timeout=20,
        headers={"User-Agent": "Mozilla/5.0"},
    )
    response.raise_for_status()
    payload = response.json()["quoteResponse"]["result"]
    return {"ok": True, "symbol": symbol, "results": payload}


def currency_convert(amount: float, from_currency: str, to_currency: str) -> dict:
    response = requests.get(
        f"https://api.frankfurter.app/latest?amount={amount}&from={from_currency.upper()}&to={to_currency.upper()}",
        timeout=20,
        headers={"User-Agent": "Mozilla/5.0"},
    )
    response.raise_for_status()
    return {"ok": True, "result": response.json()}


def wiki_search(query: str, limit: int = 5) -> dict:
    response = requests.get(
        "https://en.wikipedia.org/w/api.php",
        params={
            "action": "query",
            "list": "search",
            "srsearch": query,
            "format": "json",
            "srlimit": limit,
        },
        timeout=20,
        headers={"User-Agent": "Mozilla/5.0"},
    )
    response.raise_for_status()
    return {"ok": True, "query": query, "results": response.json()["query"]["search"]}


def arxiv_search(query: str, max_results: int = 5) -> dict:
    response = requests.get(
        "https://export.arxiv.org/api/query",
        params={"search_query": f"all:{query}", "start": 0, "max_results": max_results},
        timeout=30,
        headers={"User-Agent": "Mozilla/5.0"},
    )
    response.raise_for_status()
    root = ET.fromstring(response.text)
    ns = {"atom": "http://www.w3.org/2005/Atom", "arxiv": "http://arxiv.org/schemas/atom"}
    items = []
    for entry in root.findall("atom:entry", ns):
        items.append(
            {
                "id": entry.findtext("atom:id", default="", namespaces=ns),
                "title": " ".join((entry.findtext("atom:title", default="", namespaces=ns) or "").split()),
                "summary": " ".join((entry.findtext("atom:summary", default="", namespaces=ns) or "").split()),
                "published": entry.findtext("atom:published", default="", namespaces=ns),
                "updated": entry.findtext("atom:updated", default="", namespaces=ns),
            }
        )
    return {"ok": True, "query": query, "count": len(items), "results": items}


def wayback_search(url: str, limit: int = 5) -> dict:
    response = requests.get(
        "https://web.archive.org/cdx/search/cdx",
        params={"url": url, "output": "json", "limit": limit, "filter": "statuscode:200", "from": "1996"},
        timeout=30,
        headers={"User-Agent": "Mozilla/5.0"},
    )
    response.raise_for_status()
    rows = response.json()
    if len(rows) <= 1:
        return {"ok": True, "url": url, "results": []}
    header = rows[0]
    results = []
    for row in rows[1:]:
        item = dict(zip(header, row))
        timestamp = item.get("timestamp", "")
        archived = f"https://web.archive.org/web/{timestamp}/{url}"
        results.append({"timestamp": timestamp, "statuscode": item.get("statuscode"), "digest": item.get("digest"), "archive_url": archived})
    return {"ok": True, "url": url, "count": len(results), "results": results}

