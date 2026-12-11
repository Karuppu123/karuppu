import base64
import csv
import io
import os
import time
import requests
import struct
import zlib
from flask import Response
import tempfile
import openpyxl
import yfinance as yf
from watchlist import FALLBACK_SYMBOLS, ALERT_WATCHLIST, DEAD_TICKERS


from flask import Flask, render_template, jsonify, request, send_file, Response

os.makedirs("/tmp/py-yfinance", exist_ok=True)
yf.set_tz_cache_location("/tmp/py-yfinance")

app = Flask(__name__)

SESSION = requests.Session()
SESSION.headers.update({
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "text/csv,application/json,text/plain,*/*",
    "Referer": "https://nseindia.com",
})

ALL_SYMBOLS = []
SYM_TIME = 0
PRICE_CACHE = {}




def get_all_nse_symbols():
    global ALL_SYMBOLS, SYM_TIME
    if ALL_SYMBOLS and time.time() - SYM_TIME < 86400:
        return ALL_SYMBOLS

    urls = [
        "https://nseindia.com",
        "https://nseindia.com",
    ]
    for url in urls:
        try:
            r = SESSION.get(url, timeout=8)
            if r.status_code == 200 and "SYMBOL" in r.text[:200]:
                reader = csv.DictReader(io.StringIO(r.text))
                syms = [
                    row["SYMBOL"].strip().upper()
                    for row in reader
                    if row.get("SERIES", "").strip() == "EQ" and row.get("SYMBOL")
                ]
                if len(syms) > 100:
                    ALL_SYMBOLS = sorted(list(set(syms)))
                    SYM_TIME = time.time()
                    return ALL_SYMBOLS
        except Exception:
            continue

    return ALL_SYMBOLS or sorted(list(set(FALLBACK_SYMBOLS)))


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/symbols")
def api_symbols():
    return jsonify(get_all_nse_symbols())


@app.route("/api/prices", methods=["POST"])
def api_prices():
    symbols = [
        s.strip().upper().replace(".NS", "")
        for s in (request.json or {}).get("symbols", [])
        if s.strip()
    ]
    if not symbols:
        return jsonify([])

    now = time.time()
    results_map = {}
    to_fetch = []

    for sym in symbols:
        if sym in PRICE_CACHE and now - PRICE_CACHE[sym]["t"] < 20:
            results_map[sym] = PRICE_CACHE[sym]["d"]
        else:
            to_fetch.append(sym)

    if to_fetch:
        tickers = [f"{s}.NS" for s in to_fetch]
        try:
            # 5m intraday candles over 5d ensures latest session price & exact previous close
            df = yf.download(
                tickers,
                period="5d",
                interval="5m",
                group_by="ticker",
                threads=True,
                progress=False,
            )
            for sym in to_fetch:
                ticker = f"{sym}.NS"
                try:
                    sub = df[ticker] if len(to_fetch) > 1 else df
                    sub = sub.dropna(subset=["Close"])
                    if sub.empty:
                        raise ValueError("Empty data")

                    if sub.index.tz is None:
                        sub.index = sub.index.tz_localize("UTC").tz_convert("Asia/Kolkata")
                    else:
                        sub.index = sub.index.tz_convert("Asia/Kolkata")

                    dates = sorted(list(set(sub.index.date)))
                    latest_day = sub[sub.index.date == dates[-1]]

                    price = float(latest_day["Close"].iloc[-1])
                    day_high = float(latest_day["High"].max())
                    day_low = float(latest_day["Low"].min())

                    if len(dates) >= 2:
                        prev_day = sub[sub.index.date == dates[-2]]
                        prev = float(prev_day["Close"].iloc[-1])
                    else:
                        prev = price

                    chg = round(price - prev, 2)
                    pct = round((chg / prev) * 100, 2) if prev else 0.0

                    row = {
                        "symbol": sym,
                        "price": round(price, 2),
                        "change": chg,
                        "pct": pct,
                        "day_high": round(day_high, 2),
                        "day_low": round(day_low, 2),
                        "from_high": round(day_high - price, 2),
                        "from_low": round(price - day_low, 2),
                    }
                    PRICE_CACHE[sym] = {"t": now, "d": row}
                    results_map[sym] = row
                    continue
                except Exception:
                    pass
                results_map[sym] = {
                    "symbol": sym,
                    "price": "N/A",
                    "change": 0,
                    "pct": 0,
                    "day_high": 0,
                    "day_low": 0,
                    "from_high": 0,
                    "from_low": 0,
                }
        except Exception:
            for sym in to_fetch:
                results_map[sym] = {
                    "symbol": sym,
                    "price": "N/A",
                    "change": 0,
                    "pct": 0,
                    "day_high": 0,
                    "day_low": 0,
                    "from_high": 0,
                    "from_low": 0,
                }

    return jsonify([results_map[s] for s in symbols])


@app.route("/api/export", methods=["POST"])
def api_export():
    payload = request.get_json(silent=True) or {}
    rows = payload.get("stocks", [])

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "NSE Screener"
    ws.append(["Symbol", "Live Price (INR)", "Value Diff", "Change (%)", "Day High", "Day Low"])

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
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    




def make_png(size):
    # Generates a solid #0f172a dark-slate PNG with a #38bdf8 sky-blue inner square
    bg = b"\x0f\x17\x2a\xff"
    fg = b"\x38\xbd\xf8\xff"
    margin = size // 4
    rows = []
    for y in range(size):
        row = bytearray(b"\x00")
        for x in range(size):
            if margin <= x < size - margin and margin <= y < size - margin:
                row.extend(fg)
            else:
                row.extend(bg)
        rows.append(bytes(row))
    raw = b"".join(rows)

    def chunk(tag, data):
        return struct.pack("!I", len(data)) + tag + data + struct.pack("!I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack("!IIBBBBB", size, size, 8, 6, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")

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
        "description": "Real-time NSE & BSE stock watchlist and portfolio tracker",
        "start_url": "/",
        "display": "standalone",
        "background_color": "#0f172a",
        "theme_color": "#0f172a",
        "orientation": "portrait",
        "icons": [
            {
                "src": "/icon-192.png",
                "sizes": "192x192",
                "type": "image/png",
                "purpose": "any"
            },
            {
                "src": "/icon-512.png",
                "sizes": "512x512",
                "type": "image/png",
                "purpose": "any maskable"
            }
        ]
    })




WA_PHONE = "917695887258"
WA_API_KEY = "MFZxwhSxKUa9"

MIN_ALERT_PCT = 5.0
MAX_ALERT_PCT = 7.0
ALERTED_TODAY = {}

ALERT_WATCHLIST = [
    s.strip().upper()
    for s in ALERT_WATCHLIST
    if s.strip()
    and not s.strip().upper().endswith(("-SM", "-ST", "-BE" "-RR"))
    and s.strip().upper() not in DEAD_TICKERS
]


def send_whatsapp_alert(message):
    try:
        base_url = "http://" + "api." + "textmebot.com" + "/send.php"
        url = f"{base_url}?recipient={WA_PHONE}&apikey={WA_API_KEY}&text={requests.utils.quote(message)}"
        res = requests.get(url, timeout=10)
        time.sleep(6)
        return res.text
    except Exception as e:
        return str(e)
        

@app.route("/api/test-wa", methods=["GET"])
def api_test_wa():
    reply = send_whatsapp_alert("✅ Test Alert: Python + Vercel + WhatsApp connected!")
    return jsonify({"status": "ok", "textmebot_reply": reply})

BATCH_INDEX = 0
BATCH_SIZE = 100

LOCAL_CACHE = {}

def get_alerted_today_set(today_str):
    alerted = {k for k in LOCAL_CACHE if k.endswith(today_str)}
    kv_url = os.environ.get("KV_REST_API_URL")
    kv_token = os.environ.get("KV_REST_API_TOKEN")
    if kv_url and kv_token:
        try:
            r = requests.get(
                f"{kv_url}/smembers/alerted_{today_str}",
                headers={"Authorization": f"Bearer {kv_token}"},
                timeout=3,
            ).json()
            for sym in (r.get("result") or []):
                alerted.add(f"{sym}_{today_str}")
                LOCAL_CACHE[f"{sym}_{today_str}"] = True
        except Exception:
            pass
    return alerted

def mark_stock_alerted(sym, today_str):
    LOCAL_CACHE[f"{sym}_{today_str}"] = True
    kv_url = os.environ.get("KV_REST_API_URL")
    kv_token = os.environ.get("KV_REST_API_TOKEN")
    if kv_url and kv_token:
        try:
            headers = {"Authorization": f"Bearer {kv_token}"}
            requests.get(f"{kv_url}/sadd/alerted_{today_str}/{sym}", headers=headers, timeout=3)
            requests.get(f"{kv_url}/expire/alerted_{today_str}/86400", headers=headers, timeout=3)
        except Exception:
            pass
            
@app.route("/api/check-alerts", methods=["GET"])
def api_check_alerts():
    try:
        today_str = time.strftime("%Y-%m-%d")

        # --- PASTE THIS BLOCK RIGHT HERE ---
        source_list = ALERT_WATCHLIST if ALERT_WATCHLIST else FALLBACK_SYMBOLS
        alerted_keys = get_alerted_today_set(today_str)
        remaining_syms = [
            s for s in source_list
            if f"{s}_{today_str}" not in alerted_keys
        ]

        if not remaining_syms:
            return jsonify({"status": "ok", "message": "All stocks alerted today", "remaining_count": 0})

        total_batches = max(1, (len(remaining_syms) + BATCH_SIZE - 1) // BATCH_SIZE)
        current_batch = int(time.time() // 60) % total_batches
        start = current_batch * BATCH_SIZE
        symbols = remaining_syms[start : start + BATCH_SIZE]
        # --- END OF PASTED BLOCK ---

        tickers = [f"{s}.NS" for s in symbols]
        triggered = []
        alert_lines = []
        
        # ... keep your existing yf.download and 5%–7% check loop below ...
        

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
            msg = "🚨 NSE 5%–7% Gain Alerts:\n" + "\n".join(alert_lines)
            send_whatsapp_alert(msg)

        return jsonify({
            "status": "ok",
            "batch": f"{start + 1}-{start + len(symbols)} of {len(all_syms)}",
            "checked": len(symbols),
            "alerts_sent": triggered,
        })
    except Exception as err:
        return jsonify({"status": "error", "details": str(err)}), 200
        


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)


            
