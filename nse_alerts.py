def build_news_and_filings_alert(
    symbol="", max_age_mins=MAX_AGE_MINUTES, mark_sent=True
):
  clean_sym = symbol.strip().upper()

  event_items, raw_filings = fetch_corporate_events_and_filings(
      symbol=clean_sym, max_age_mins=max_age_mins
  )
  news_items = _fetch_market_news(
      symbol=clean_sym, max_age_mins=max_age_mins
  )

  combined = event_items + news_items
  combined.sort(key=lambda x: x["mins_ago"])

  sent_today = _load_sent_cache() if mark_sent else set()
  new_lines = []
  seen_now = set()

  for art in combined:
    if art["title"] not in sent_today and art["title"] not in seen_now:
      if mark_sent:
        sent_today.add(art["title"])
      seen_now.add(art["title"])

      if art["source"] == "EVENT":
        tag = "📊 [Event]"
      elif art["source"] == "FILING":
        tag = "🏛️ [Filing]"
      else:
        tag = "📰 [News]"

      safe_title = html.escape(art["title"])
      safe_link = html.escape(art["link"], quote=True) if art.get("link") else ""
      headline = (
          f'<a href="{safe_link}">{safe_title}</a>'
          if safe_link
          else safe_title
      )
      new_lines.append(f"• {tag} {headline} ({art['mins_ago']}m)")

  debug = {
      "filing_raw_count": raw_filings,
      "events_and_filings_matched": len(event_items),
      "news_matched": len(news_items),
      "new_unsent": len(new_lines),
  }

  if not new_lines:
    return [], [], debug

  if mark_sent:
    _save_sent_cache(sent_today)

  header = (
      f"⚡ <b>All {len(new_lines)} New {html.escape(clean_sym or 'NSE/BSE')}"
      f" Events, Filings &amp; News (Last {max_age_mins}m):</b>\n"
  )
  full_message = header + "\n".join(new_lines)

  return [full_message], new_lines, debug
