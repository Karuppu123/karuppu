import os
import time
import threading
import requests
import openpyxl
from flask import Flask, render_template, jsonify, request

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
app = Flask(__name__, template_folder=os.path.join(BASE_DIR, "templates"))

NSE_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Accept": "*/*",
    "Accept-Language": "en-US,en;q=0.9",
    "Referer": "https://nseindia.com",
}

SESSION = requests.Session()
SESSION_TIME = 0
PRICE_CACHE = {}  # {symbol: {"time": timestamp, "data": dict}}
LOCK = threading.Lock()


def refresh_nse_session():
    global SESSION_TIME
    if time.time() - SESSION_TIME < 240:  # Refresh cookies every 4 minutes
        return
    try:
        SESSION.get("https://nseindia.com", headers=NSE_HEADERS, timeout=8)
        SESSION_TIME = time.time()
    except Exception:
        pass


def fetch_single_nse(symbol):
    sym = symbol.replace(".NS", "").replace(".BO", "").strip().upper()
    now = time.time()

    # Return cached price if fetched within the last 10 seconds
    if sym in PRICE_CACHE and (now - PRICE_CACHE[sym]["time"] < 10):
        return PRICE_CACHE[sym]["data"]

    refresh_nse_session()
    url = f"https://nseindia.comapi/quote-equity?symbol={sym}"

    try:
        res = SESSION.get(url, headers=NSE_HEADERS, timeout=6)
        if res.status_code in (401, 403):
            # Cookie expired; refresh once and retry
            global SESSION_TIME
            SESSION_TIME = 0
            refresh_nse_session()
            res = SESSION.get(url, headers=NSE_HEADERS, timeout=6)

        data = res.json()
        p_info = data.get("priceInfo", {})
        if not p_info or "lastPrice" not in p_info:
            raise ValueError("No NSE priceInfo")

        price = round(float(p_info["lastPrice"]), 2)
        prev_close = round(float(p_info.get("previousClose", price)), 2)
        intra = p_info.get("intraDayHighLow", {})
        day_high = round(float(intra.get("max", price)), 2)
        day_low = round(float(intra.get("min", price)), 2)

        change = round(price - prev_close, 2)
        pct_change = round((change / prev_close) * 100, 2) if prev_close else 0.0
        high_pct = round(((day_high - prev_close) / prev_close) * 100, 2) if prev_close else 0.0
        low_pct = round(((day_low - prev_close) / prev_close) * 100, 2) if prev_close else 0.0

        entry = {
            "symbol": sym,
            "full_symbol": sym,
            "price": price,
            "day_high": day_high,
            "high_pct": high_pct,
            "day_low": day_low,
            "low_pct": low_pct,
            "change": change,
            "pct_change": pct_change,
        }
    except Exception:
        entry = {
            "symbol": sym,
            "full_symbol": sym,
            "price": "N/A",
            "day_high": "N/A",
            "high_pct": 0,
            "day_low": "N/A",
            "low_pct": 0,
            "change": 0,
            "pct_change": 0,
        }

    PRICE_CACHE[sym] = {"time": now, "data": entry}
    return entry


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/prices", methods=["POST"])
def api_prices():
    symbols = request.json.get("symbols", [])
    with LOCK:
        results = [fetch_single_nse(s) for s in symbols]
    return jsonify(results)


@app.route("/api/parse-excel", methods=["POST"])
def parse_excel():
    if "file" not in request.files:
        return jsonify({"status": "error", "message": "No file selected"}), 400
    file = request.files["file"]
    wb = openpyxl.load_workbook(file, data_only=True)
    sheet = wb.active
    symbols = []
    for row in sheet.iter_rows(values_only=True):
        if not row or not row:
            continue
        sym = str(row).strip().upper().replace(".NS", "").replace(".BO", "")
        if sym and sym not in ("SYMBOL", "SYMBOLS", "STOCK", "TICKER", "NAME"):
            symbols.append(sym)
    return jsonify({"status": "ok", "symbols": list(dict.fromkeys(symbols))})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
    
