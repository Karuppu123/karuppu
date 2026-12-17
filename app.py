import io
import struct
import zlib

from flask import Flask, Response, jsonify, render_template, request, send_file
from logger_config import LOG_BUFFER, get_logger
from nse_alerts import build_news_and_filings_alert
import openpyxl
from stock_fetcher import fetch_batch_prices, get_all_nse_symbols
from telegram_bot import run_price_gain_scanner, send_telegram_alert

logger = get_logger(__name__)
app = Flask(__name__)


@app.route("/")
def index():
  logger.info("Home page (index.html) loaded")
  return render_template("index.html")


@app.route("/api/logs")
def api_logs():
  return jsonify({"logs": list(reversed(LOG_BUFFER))})


@app.route("/api/symbols")
def api_symbols():
  return jsonify(get_all_nse_symbols())


@app.route("/api/prices", methods=["POST"])
def api_prices():
  symbols = (request.json or {}).get("symbols", [])
  return jsonify(fetch_batch_prices(symbols))


@app.route("/api/export", methods=["POST"])
def api_export():
  payload = request.get_json(silent=True) or {}
  rows = payload.get("stocks", [])
  wb = openpyxl.Workbook()
  ws = wb.active
  ws.title = "NSE Screener"
  ws.append([
      "Symbol",
      "Live Price (INR)",
      "Value Diff",
      "Change (%)",
      "Day High",
      "Day Low",
  ])
  for item in rows:
    ws.append([
        item.get("symbol", ""),
        item.get("price", ""),
        item.get("change", ""),
        item.get("pct_change", ""),
        item.get("high", ""),
        item.get("low", ""),
    ])
  buf = io.BytesIO()
  wb.save(buf)
  buf.seek(0)
  return send_file(
      buf,
      as_attachment=True,
      download_name="NSE_Live_Screener.xlsx",
      mimetype=(
          "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
      ),
  )


def make_png(size):
  bg, fg, margin = b"\x0f\x17\x2a\xff", b"\x38\xbd\xf8\xff", size // 4
  rows = [
      bytes(
          bytearray(b"\x00")
          + b"".join(
              fg
              if (margin <= x < size - margin and margin <= y < size - margin)
              else bg
              for x in range(size)
          )
      )
      for y in range(size)
  ]
  raw = b"".join(rows)

  def chunk(tag, data):
    return (
        struct.pack("!I", len(data))
        + tag
        + data
        + struct.pack("!I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    )

  ihdr = struct.pack("!IIBBBBB", size, size, 8, 6, 0, 0, 0)
  return (
      b"\x89PNG\r\n\x1a\n"
      + chunk(b"IHDR", ihdr)
      + chunk(b"IDAT", zlib.compress(raw, 9))
      + chunk(b"IEND", b"")
  )


@app.route("/icon-192.png")
def icon_192():
  return Response(make_png(192), mimetype="image/png")


@app.route("/icon-512.png")
def icon_512():
  return Response(make_png(512), mimetype="image/png")


@app.route("/manifest.json")
def manifest():
  return jsonify({
      "id": "/",
      "name": "NSE Live Watchlist",
      "short_name": "NSE Watchlist",
      "start_url": "/",
      "display": "standalone",
      "background_color": "#0f172a",
      "theme_color": "#0f172a",
      "icons": [
          {"src": "/icon-192.png", "sizes": "192x192", "type": "image/png"},
          {"src": "/icon-512.png", "sizes": "512x512", "type": "image/png"},
      ],
  })


@app.route("/api/test-tg", methods=["GET"])
def api_test_tg():
  reply = send_telegram_alert(
      "✅ Test Alert: Python + Vercel + Telegram Bot connected!"
  )
  return jsonify({"status": "ok", "telegram_reply": reply})


@app.route("/api/check-alerts", methods=["GET"])
def api_check_alerts():
  try:
    return jsonify(run_price_gain_scanner())
  except Exception as err:
    return jsonify({"status": "error", "details": str(err)}), 200


@app.route("/api/check-news", methods=["GET"])
def api_check_news():
  try:
    symbol = request.args.get("symbol", "").strip().upper()
    mins = int(request.args.get("mins", 60))
    view_only = request.args.get("view") == "1"
    messages, updates, debug = build_news_and_filings_alert(
        symbol=symbol, max_age_mins=mins, mark_sent=not view_only
    )
    if not view_only:
      for msg in messages:
        send_telegram_alert(msg)
    return jsonify({
        "status": "ok",
        "symbol": symbol or "NSE_MARKET",
        "window_mins": mins,
        "messages_sent": 0 if view_only else len(messages),
        "new_updates_sent": len(updates),
        "updates": updates,
        "debug": debug,
    })
  except Exception as err:
    return jsonify({"status": "error", "details": str(err)}), 200


if __name__ == "__main__":
  app.run(host="0.0.0.0", port=5000)
