import json
import os
import time
import urllib.parse
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
import requests

CACHE_FILE = "/tmp/sent_news.json"
MAX_AGE_MINUTES = 60

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "application/rss+xml, application/xml, text/xml, */*",
}


def _load_sent_cache():
    today_str = time.strftime("%Y-%m-%d")
    try:
        if os.path.exists(CACHE_FILE):
            with open(CACHE_FILE, "r") as f:
                data = json.load(f)
                if data.get("date") == today_str:
                    return set(data.get("titles", []))
    except Exception:
        pass
    return set()


def _save_sent_cache(sent_set):
    today_str = time.strftime("%Y-%m-%d")
    try:
        with open(CACHE_FILE, "w") as f:
            json.dump({"date": today_str, "titles": list(sent_set)}, f)
    except Exception:
        pass


def fetch_all_fresh_news(query="NSE stock market India", max_age_mins=MAX_AGE_MINUTES):
    encoded_q = urllib.parse.quote(query)
    rss_url = "https://google.com" + encoded_q + "&hl=en-IN&gl=IN&ceid=IN:en"

    articles = []
    now_utc = datetime.now(timezone.utc)
    debug = {
        "rss_url": rss_url,
        "total_rss_items": 0,
        "matched_within_window": 0,
        "fetch_error": None,
    }

    try:
        res = requests.get(rss_url, headers=HEADERS, timeout=10)
        debug["http_status"] = res.status_code
        res.raise_for_status()
        root = ET.fromstring(res.text)

        all_items = root.findall("./channel/item")
        debug["total_rss_items"] = len(all_items)

        for item in all_items:
            title = (item.findtext("title") or "").strip()
            pub_date_str = (item.findtext("pubDate") or "").strip()
            if not title or not pub_date_str:
                continue

            try:
                pub_dt = parsedate_to_datetime(pub_date_str)
                age_mins = (now_utc - pub_dt).total_seconds() / 60.0
            except Exception:
                continue

            if -10 <= age_mins <= max_age_mins:
                articles.append({
                    "title": title,
                    "mins_ago": max(0, int(round(age_mins))),
                })

        articles.sort(key=lambda x: x["mins_ago"])
        debug["matched_within_window"] = len(articles)
    except Exception as exc:
        debug["fetch_error"] = str(exc)

    return articles, debug


def get_all_new_updates_messages(symbol="", max_age_mins=MAX_AGE_MINUTES):
    clean_sym = symbol.strip().upper()
    query = f"{clean_sym} share NSE" if clean_sym else "NSE stock market India"

    sent_today = _load_sent_cache()
    fresh_articles, debug = fetch_all_fresh_news(query=query, max_age_mins=max_age_mins)

    new_lines = []
    for art in fresh_articles:
        if art["title"] not in sent_today:
            sent_today.add(art["title"])
            new_lines.append(f"• {art['title']} ({art['mins_ago']}m ago)")

    if not new_lines:
        return [], [], debug

    _save_sent_cache(sent_today)

    header = f"⚡ *All New {clean_sym or 'NSE'} Updates (Last {max_age_mins}m):*\n"
    chunks = []
    for i in range(0, len(new_lines), 15):
        batch = "\n".join(new_lines[i : i + 15])
        chunks.append((header if i == 0 else "") + batch)

    return chunks, new_lines, debug
    
