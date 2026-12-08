import csv
import io
import os
import re
import time
from concurrent.futures import ThreadPoolExecutor
import requests
import openpyxl
import yfinance as yf
from flask import Flask, render_template, jsonify, request, send_file

os.makedirs("/tmp/py-yfinance", exist_ok=True)
yf.set_tz_cache_location("/tmp/py-yfinance")


app = Flask(__name__)

SESSION = requests.Session()
SESSION.headers.update({
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
})

ALL_SYMBOLS = []
SYM_TIME = 0
PRICE_CACHE = {}
IGNORE_WORDS = {"SYMBOL", "SYMBOLS", "STOCK", "STOCKS", "TICKER", "NAME", "COMPANY", "SR", "NO", "S.NO", "SL"}


def get_all_nse_symbols():
    global ALL_SYMBOLS, SYM_TIME
    if ALL_SYMBOLS and time.time() - SYM_TIME < 86400:
        return ALL_SYMBOLS
    try:
        url = "https://nseindia.com"
        r = SESSION.get(url, timeout=8)
        if r.status_code == 200:
            reader = csv.DictReader(io.StringIO(r.text))
            syms = [
                row["SYMBOL"].strip().upper()
                for row in reader
                if row.get("SERIES", "").strip() == "EQ" and row.get("SYMBOL")
            ]
            if syms:
                ALL_SYMBOLS = sorted(list(set(syms)))
                SYM_TIME = time.time()
                return ALL_SYMBOLS
    except Exception:
        pass
    return ALL_SYMBOLS or ["RELIANCE", "TCS", "INFY", "HDFCBANK", "ICICIBANK", "SBIN", "BHARTIARTL", "ITC"]


def _fetch_one(sym):
    now = time.time()
    if sym in PRICE_CACHE and now - PRICE_CACHE[sym]["t"] < 15:
        return PRICE_CACHE[sym]["d"]
    try:
        hist = yf.Ticker(f"{sym}.NS").history(period="5d")
        closes = hist["Close"].dropna()
        if len(closes) >= 1:
            price = float(closes.iloc[-1])
            prev = float(closes.iloc[-2]) if len(closes) >= 2 else price
            highs = hist["High"].dropna()
            lows = hist["Low"].dropna()
            day_high = float(highs.iloc[-1]) if len(highs) >= 1 else price
            day_low = float(lows.iloc[-1]) if len(lows) >= 1 else price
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
            return row
    except Exception:
        pass
    row = {"symbol": sym, "price": "N/A", "change": 0, "pct": 0, "day_high": 0, "day_low": 0, "from_high": 0, "from_low": 0}
    PRICE_CACHE[sym] = {"t": now, "d": row}
    return row


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/symbols")
def api_symbols():
    return jsonify(get_all_nse_symbols())


@app.route("/api/prices", methods=["POST"])
def api_prices():
    symbols = [s.strip().upper().replace(".NS", "") for s in (request.json or {}).get("symbols", []) if s.strip()]
    if not symbols:
        return jsonify([])

    now = time.time()
    results_map = {}
    to_fetch = []

    for sym in symbols:
        if sym in PRICE_CACHE and now - PRICE_CACHE[sym]["t"] < 30:
            results_map[sym] = PRICE_CACHE[sym]["d"]
        else:
            to_fetch.append(sym)

        if to_fetch:
        tickers = [f"{s}.NS" for s in to_fetch]
        try:
            # Fetch 5 days of 5-minute intraday candles (always has the latest session's trades)
            df = yf.download(tickers, period="5d", interval="5m", group_by="ticker", threads=True, progress=False)
            
            for sym in to_fetch:
                ticker = f"{sym}.NS"
                try:
                    sub = df[ticker] if len(to_fetch) > 1 else df
                    sub = sub.dropna(subset=["Close"])
                    if sub.empty:
                        raise ValueError("No data")

                    # Convert UTC index to IST (Asia/Kolkata) so dates split cleanly at midnight IST
                    if sub.index.tz is None:
                        sub.index = sub.index.tz_localize("UTC").tz_convert("Asia/Kolkata")
                    else:
                        sub.index = sub.index.tz_convert("Asia/Kolkata")

                    # Group candles by trading date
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
                results_map[sym] = {"symbol": sym, "price": "N/A", "change": 0, "pct": 0, "day_high": 0, "day_low": 0, "from_high": 0, "from_low": 0}
        except Exception:
            for sym in to_fetch:
                results_map[sym] = {"symbol": sym, "price": "N/A", "change": 0, "pct": 0, "day_high": 0, "day_low": 0, "from_high": 0, "from_low": 0}

    return jsonify([results_map[s] for s in symbols])
    


@app.route("/api/parse-excel", methods=["POST"])
def api_parse_excel():
    file = request.files.get("file")
    if not file:
        return jsonify({"symbols": []}), 400
    try:
        wb = openpyxl.load_workbook(file, data_only=True, read_only=True)
        syms = []
        for sheet in wb.worksheets:
            for row in sheet.iter_rows(values_only=True):
                if not row:
                    continue
                for cell in row:
                    if cell is None:
                        continue
                    s = str(cell).strip().upper().replace(".NS", "").replace(".BO", "")
                    if re.match(r"^[A-Z][A-Z0-9&-]{1,19}$", s) and s not in IGNORE_WORDS:
                        syms.append(s)
                        break
        wb.close()
        return jsonify({"symbols": list(dict.fromkeys(syms))})
    except Exception as e:
        return jsonify({"symbols": [], "error": str(e)}), 400


@app.route("/api/export-excel", methods=["POST"])
def api_export_excel():
    rows = (request.json or {}).get("rows", [])
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "NSE Live Prices"
    ws.append(["Symbol", "Live Price", "Value Diff", "Change %", "Day High", "High - Curr", "Day Low", "Curr - Low"])
    for r in rows:
        ws.append([
            r.get("symbol", ""),
            r.get("price", ""),
            r.get("change", 0),
            r.get("pct", 0),
            r.get("day_high", ""),
            r.get("from_high", 0),
            r.get("day_low", ""),
            r.get("from_low", 0),
        ])
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return send_file(
        buf,
        as_attachment=True,
        download_name="nse_watchlist.xlsx",
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)

    
