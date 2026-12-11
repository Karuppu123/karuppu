import json
import os
import time
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
import requests
import xml.etree.ElementTree as ET
from urllib.parse import quote

CACHE_FILE = "/tmp/sent_news.json"
MAX_AGE_MINUTES = 60  # Only send news published in the last 60 minutes

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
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

def fetch_fresh_stock_news(query="NSE stock market India", limit=5, max_age_mins=MAX_AGE_MINUTES):
    """Fetches ONLY fresh headlines published within the last `max_age_mins` minutes."""
    # 'when:1h' tells Google News RSS to return only updates from the past 1 hour
    fresh_query = f"{query} when:1h"
    host = "https://news." + "google.com"
    path = "/rss/search?q="
    rss_url = f"https://google.com{quote(fresh_query)}&hl=en-IN&gl=IN&ceid=IN:en"
    articles = []
    now_utc = datetime.now(timezone.utc)

    try:
        res = requests.get(rss_url, headers=HEADERS, timeout=8)
        if res.status_code == 200:
            root = ET.fromstring(res.text)
            for item in root.findall("./channel/item"):
                title = (item.findtext("title") or "").strip()
                pub_date_str = (item.findtext("pubDate") or "").strip()
                if not title or not pub_date_str:
                    continue

                # Verify exact age in minutes
                pub_dt = parsedate_to_datetime(pub_date_str)
                age_mins = (now_utc - pub_dt).total_seconds() / 60.0

                if 0 <= age_mins <= max_age_mins:
                    articles.append({
                        "title": title,
                        "mins_ago": int(round(age_mins))
                    })
                    if len(articles) >= limit:
                        break
    except Exception:
        pass

    return articles

def get_new_updates_message(symbol="", limit=5, max_age_mins=MAX_AGE_MINUTES):
    """Returns a WhatsApp message containing ONLY brand-new updates not yet sent today."""
    clean_sym = symbol.strip().upper()
    query = f"{clean_sym} share NSE" if clean_sym else "Indian stock market NSE breaking news"

    sent_today = _load_sent_cache()
    fresh_articles = fetch_fresh_stock_news(query=query, limit=limit, max_age_mins=max_age_mins)

    new_lines = []
    for art in fresh_articles:
        if art["title"] not in sent_today:
            sent_today.add(art["title"])
            new_lines.append(f"• {art['title']} ({art['mins_ago']}m ago)")

    if not new_lines:
        return None, []

    _save_sent_cache(sent_today)
    header = f"⚡ *New {clean_sym or 'NSE'} Update:*\n"
    return header + "\n".join(new_lines), new_lines
    
