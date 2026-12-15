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
MAX_AGE_MINUTES = 120

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "application/json, application/rss+xml, application/xml, text/xml, */*",
    "Referer": "https://bseindia.com",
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

def _fetch_exchange_announcements(symbol="", max_age_mins=MAX_AGE_MINUTES):
    """Fetches official corporate announcements via open Indian financial RSS feeds (no 403 blocks)."""
    filing_feeds = [
        "https://www." + "moneycontrol.com" + "/rss/announcements.xml",
        "https://economictimes." + "indiatimes.com" + "/markets/stocks/announcements/rssfeeds/2146843.cms",
    ]
    watchlist_set = {s.strip().upper() for s in ALERT_WATCHLIST if s.strip()}
    articles = []
    now_utc = datetime.now(timezone.utc)
    debug_info = {"filing_raw_count": 0}

    for feed_url in filing_feeds:
        try:
            res = requests.get(feed_url, headers=HEADERS, timeout=8)
            if res.status_code != 200:
                continue
            root = ET.fromstring(res.text)
            items = root.findall("./channel/item")
            debug_info["filing_raw_count"] += len(items)

            for item in items:
                title = (item.findtext("title") or "").strip()
                link = (item.findtext("link") or "").strip()
                pub_date_str = (item.findtext("pubDate") or "").strip()
                if not title or not pub_date_str:
                    continue

                upper_title = title.upper()
                if symbol:
                    if symbol not in upper_title:
                        continue
                elif watchlist_set:
                    if not any(sym in upper_title for sym in watchlist_set):
                        continue

                try:
                    pub_dt = parsedate_to_datetime(pub_date_str)
                    age_mins = (now_utc - pub_dt).total_seconds() / 60.0
                except Exception:
                    continue

                if -15 <= age_mins <= max_age_mins:
                    articles.append({
                        "source": "FILING",
                        "title": title,
                        "link": link,
                        "mins_ago": max(0, int(round(age_mins))),
                    })
        except Exception:
            continue

    return articles, debug_info


def _fetch_market_news(symbol="", max_age_mins=MAX_AGE_MINUTES):
    feeds = [
        "https://economictimes." + "indiatimes.com" + "/markets/stocks/rssfeeds/2146842.cms",
        "https://www." + "moneycontrol.com" + "/rss/marketreports.xml",
        "https://www." + "livemint.com" + "/rss/markets",
    ]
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
                link = (item.findtext("link") or "").strip()
                pub_date_str = (item.findtext("pubDate") or "").strip()
                if not title or not pub_date_str:
                    continue

                if symbol and symbol not in title.upper():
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
                        "link": link,
                        "mins_ago": max(0, int(round(age_mins))),
                    })
        except Exception:
            continue

    return articles

def build_news_and_filings_alert(symbol="", max_age_mins=MAX_AGE_MINUTES):
    clean_sym = symbol.strip().upper()

    filing_items, filing_debug = _fetch_exchange_announcements(symbol=clean_sym, max_age_mins=max_age_mins)
    news_items = _fetch_market_news(symbol=clean_sym, max_age_mins=max_age_mins)

    combined = filing_items + news_items
    combined.sort(key=lambda x: x["mins_ago"])

    sent_today = _load_sent_cache()
    new_lines = []
    seen_now = set()

    for art in combined:
        if art["title"] not in sent_today and art["title"] not in seen_now:
            sent_today.add(art["title"])
            seen_now.add(art["title"])
            tag = "ðŸ›ï¸ [Filing]" if art["source"] == "FILING" else "ðŸ“° [News]"
            inline_link = f" â€” {art['link']}" if art.get("link") else ""
            new_lines.append(f"â€¢ {tag} {art['title']} ({art['mins_ago']}m ago){inline_link}")

    debug = {
        "announcements_matched": len(filing_items),
        "news_matched": len(news_items),
        "new_unsent": len(new_lines),
        **filing_debug,
    }

    if not new_lines:
        return None, [], debug

    _save_sent_cache(sent_today)

    header = f"âš¡ *All New {clean_sym or 'NSE/BSE'} News & Filings (Last {max_age_mins}m):*\n"
    message = header + "\n".join(new_lines[:15])
    if len(new_lines) > 15:
        message += f"\n...and {len(new_lines) - 15} more updates."

    return message, new_lines, debug
    
