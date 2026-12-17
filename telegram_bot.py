import os
import time

from logger_config import get_logger
import requests
from watchlist import ALERT_WATCHLIST
import yfinance as yf

logger = get_logger(__name__)

TG_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
TG_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "").strip()

MIN_ALERT_PCT = 5.0
MAX_ALERT_PCT = 7.0
ALERTED_TODAY = {}
BATCH_SIZE = 100


def send_telegram_alert(message):
  if not TG_BOT_TOKEN or not TG_CHAT_ID:
    logger.error("Telegram credentials missing")
    return False

  try:
    base_url = "https://" + "api." + "telegram.org" + "/bot"
    url = f"{base_url}{TG_BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": TG_CHAT_ID,
        "text": message[:4096],
        "parse_mode": "HTML",
        "disable_web_page_preview": True,
    }
    response = requests.post(url, json=payload, timeout=10)
    if response.status_code == 200:
      return True
    logger.error(f"Telegram API error: {response.text}")
    return False
  except Exception as e:
    logger.error(f"Telegram alert failed: {e}")
    return {"ok": False, "error": str(e)}


def run_price_gain_scanner():
  today_str = time.strftime("%Y-%m-%d")
  all_syms = [
      s.strip().upper()
      for s in ALERT_WATCHLIST
      if not s.strip().upper().endswith(("-ST", "-BE", "-SM", "-RR", "-BZ"))
  ]

  total_batches = (len(all_syms) + BATCH_SIZE - 1) // BATCH_SIZE
  current_batch = int(time.time() // 60) % total_batches
  start = current_batch * BATCH_SIZE
  symbols = all_syms[start : start + BATCH_SIZE]

  tickers = [f"{s}.NS" for s in symbols]
  triggered = []
  alert_lines = []

  df = yf.download(
      tickers,
      period="5d",
      interval="5m",
      group_by="ticker",
      threads=True,
      progress=False,
  )

  for sym in symbols:
    alert_key = f"{sym}_{today_str}"
    if alert_key in ALERTED_TODAY:
      continue

    ticker = f"{sym}.NS"
    try:
      sub = df[ticker] if len(symbols) > 1 else df
      sub = sub.dropna(subset=["Close"])
      if sub.empty:
        continue

      if sub.index.tz is None:
        sub.index = sub.index.tz_localize("UTC").tz_convert("Asia/Kolkata")
      else:
        sub.index = sub.index.tz_convert("Asia/Kolkata")

      dates = sorted(list(set(sub.index.date)))
      if len(dates) < 2:
        continue

      latest_day = sub[sub.index.date == dates[-1]]
      prev_day = sub[sub.index.date == dates[-2]]

      price = float(latest_day["Close"].iloc[-1])
      prev = float(prev_day["Close"].iloc[-1])
      pct = round(((price - prev) / prev) * 100, 2) if prev else 0.0

      if MIN_ALERT_PCT <= pct <= MAX_ALERT_PCT:
        ALERTED_TODAY[alert_key] = True
        triggered.append({"symbol": sym, "pct": pct, "price": round(price, 2)})
        alert_lines.append(f"• {sym}: +{pct}% (₹{round(price, 2)})")
    except Exception:
      continue

  if alert_lines:
    msg = "🚨 <b>NSE 5%–7% Gain Alerts:</b>\n" + "\n".join(alert_lines)
    send_telegram_alert(msg)

  return {
      "status": "ok",
      "batch": f"{start + 1}-{start + len(symbols)} of {len(all_syms)}",
      "checked": len(symbols),
      "alerts_sent": triggered,
  }
