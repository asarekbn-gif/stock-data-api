"""All Finnhub calls live here, so you can switch providers without changing the API."""

from datetime import datetime, timedelta, timezone
import json
import os
import urllib.error
import urllib.parse
import urllib.request

BASE = "https://finnhub.io/api/v1"


def _iso_utc(timestamp):
    return (
        datetime.fromtimestamp(timestamp, tz=timezone.utc)
        .isoformat(timespec="milliseconds")
        .replace("+00:00", "Z")
    )


def call(path, params):
    query = urllib.parse.urlencode(params)
    req = urllib.request.Request(
        f"{BASE}{path}?{query}",
        headers={"X-Finnhub-Token": os.environ.get("FINNHUB_KEY", "")},
    )
    try:
        with urllib.request.urlopen(req, timeout=8) as res:
            if not 200 <= res.status < 300:
                raise RuntimeError(f"Finnhub returned {res.status}")
            return json.loads(res.read().decode("utf-8"))
    except urllib.error.HTTPError as err:
        raise RuntimeError(f"Finnhub returned {err.code}") from err


def get_quote(symbol):
    q = call("/quote", {"symbol": symbol})
    if not q.get("t"):
        return None  # unknown symbol
    return {
        "symbol": symbol,
        "price": q.get("c"),
        "change": q.get("d"),
        "changePercent": q.get("dp"),
        "high": q.get("h"),
        "low": q.get("l"),
        "open": q.get("o"),
        "previousClose": q.get("pc"),
        "asOf": _iso_utc(q["t"]),
    }


def get_news(symbol):
    today = datetime.now(timezone.utc).date()
    items = call(
        "/company-news",
        {
            "symbol": symbol,
            "from": (today - timedelta(days=7)).isoformat(),
            "to": today.isoformat(),
        },
    )
    return [
        {
            "headline": n.get("headline"),
            "summary": n.get("summary"),
            "source": n.get("source"),
            "url": n.get("url"),
            "publishedAt": _iso_utc(n["datetime"]),
        }
        for n in items[:10]
    ]
