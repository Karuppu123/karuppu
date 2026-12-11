import json
import os
import time
import urllib.parse
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
import requests
from watchlist import ALERT_WATCHLIST

CACHE_FILE = "/tmp/sent_news.json"
MAX_AGE_MINUTES = 120  # 2-hour lookback + duplicate cache = zero missed news between hourly runs

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "application/rss+xml, application/xml, text/xml, text/html, */*",
    "Accept-Language": "en-US,en;q=0.9",
    "Referer": "https://nseindia.com",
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

def _fetch_nse_filings(symbol="", max_age_mins=MAX_AGE_MINUTES):
    """Fetches official NSE Corporate Announcements using a cookie session."""
    nse_home = "https://www." + "nseindia.com"
    nse_rss = "https://nsearchives." + "nseindia.com" + "/content/RSS/Online_announcements.xml"
    watchlist_set = {s.strip().upper() for s in ALERT_WATCHLIST if s.strip()}
    articles = []
    now_utc = datetime.now(timezone.utc)

    try:
        sess = requests.Session()
        sess.headers.update(HEADERS)
        # Step 1: Visit NSE homepage first to acquire session cookies
        sess.get(nse_home, timeout=6)
        # Step 2: Fetch the official announcements XML
        res = sess.get(nse_rss, timeout=8)
        if res.status_code != 200 or "<item>" not in res.text:
            return []

        root = ET.fromstring(res.text)
        for item in root.findall("./channel/item"):
            title = (item.findtext("title") or "").strip()
            pub_date_str = (item.findtext("pubDate") or "").strip()
            if not title or not pub_date_str:
                continue

            upper_title = title.upper()
            if symbol:
                if symbol not in upper_title:
                    continue
            elif watchlist_set:
                if not any(f" {sym} " in f" {upper_title} " or upper_title.startswith(sym) for sym in watchlist_set):
                    continue

            try:
                pub_dt = parsedate_to_datetime(pub_date_str)
                age_mins = (now_utc - pub_dt).total_seconds() / 60.0
            except Exception:
                continue

            if -15 <= age_mins <= max_age_mins:
                articles.append({
                    "source": "NSE",
                    "title": title,
                    "mins_ago": max(0, int(round(age_mins))),
                })
    except Exception:
        pass

    return articles

def _fetch_market_news(symbol="", max_age_mins=MAX_AGE_MINUTES):
    """Fetches fresh market headlines from Economic Times Markets, Moneycontrol & Google News."""
    feeds = []
    if symbol:
        q = urllib.parse.quote(f"{symbol} share NSE")
        feeds.append("https://news." + "google.com" + "/rss/search?q=" + q + "&hl=en-IN&gl=IN&ceid=IN:en")
    else:
        feeds.append("https://economictimes." + "indiatimes.com" + "/markets/stocks/rssfeeds/2146842.cms")
        feeds.append("https://www." + "moneycontrol.com" + "/rss/marketreports.xml")
        q = urllib.parse.quote("NSE stock market India")
        feeds.append("https://news." + "google.com" + "/rss/search?q=" + q + "&hl=en-IN&gl=IN&ceid=IN:en")

    articles = []
    now_utc = datetime.now(timezone.utc)

    for feed_url in feeds:
        try:
            res = requests.get(feed_url, headers=HEADERS, timeout=8)
            if res.status_code != 200:
                continue
            root = ET.fromstring(res.text)

            for item in root.findall("./channel/item"):
                title = (item.findtext("title") or "").strip()
                pub_date_str = (item.findtext("pubDate") or "").strip()
                if not title or not pub_date_str:
                    continue

                try:
                    pub_dt = parsedate_to_datetime(pub_date_str)
                    age_mins = (now_utc - pub_dt).total_seconds() / 60.0
                except Exception:
                    continue

                if -15 <= age_mins <= max_age_mins:
                    articles.append({
                        "source": "NEWS",
                        "title": title,
                        "mins_ago": max(0, int(round(age_mins))),
                    })
        except Exception:
            continue

    return articles

def build_news_and_filings_alert(symbol="", max_age_mins=MAX_AGE_MINUTES):
    """Returns (whatsapp_message_or_None, list_of_updates, debug_stats)."""
    clean_sym = symbol.strip().upper()

    nse_items = _fetch_nse_filings(symbol=clean_sym, max_age_mins=max_age_mins)
    news_items = _fetch_market_news(symbol=clean_sym, max_age_mins=max_age_mins)

    combined = nse_items + news_items
    combined.sort(key=lambda x: x["mins_ago"])

    sent_today = _load_sent_cache()
    new_lines = []
    seen_now = set()

    for art in combined:
        if art["title"] not in sent_today and art["title"] not in seen_now:
            sent_today.add(art["title"])
            seen_now.add(art["title"])
            tag = "🏛️ [NSE]" if art["source"] == "NSE" else "📰 [News]"
            new_lines.append(f"• {tag} {art['title']} ({art['mins_ago']}m ago)")

    debug = {
        "nse_announcements_matched": len(nse_items),
        "news_matched": len(news_items),
        "new_unsent": len(new_lines),
    }

    if not new_lines:
        return None, [], debug

    _save_sent_cache(sent_today)

    header = f"⚡ *All New {clean_sym or 'NSE'} News & Filings (Last {max_age_mins}m):*\n"
    message = header + "\n".join(new_lines[:20])
    if len(new_lines) > 20:
        message += f"\n...and {len(new_lines) - 20} more updates."

    return message, new_lines, debug
    
