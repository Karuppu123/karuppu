import os
import re
import time
import logging
from concurrent.futures import ThreadPoolExecutor
import requests
import openpyxl
import yfinance as yf
from flask import Flask, render_template, jsonify, request

logging.getLogger("yfinance").setLevel(logging.CRITICAL)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOG_FILE = os.path.join(BASE_DIR, "error.log")

logging.basicConfig(
    filename=LOG_FILE,
    level=logging.ERROR,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)

app = Flask(__name__, template_folder=os.path.join(BASE_DIR, "templates"))
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/125.0.0.0 Safari/537.36"}
CACHE = {}


def _format_row(sym, price, prev, high, low):
    price = round(float(price), 2)
    prev = round(float(prev or price), 2)
    high = round(float(high or price), 2)
    low = round(float(low or price), 2)
    chg = round(price - prev, 2)
    pct = round((chg / prev) * 100, 2) if prev else 0.0
    hpct = round(((high - prev) / prev) * 100, 2) if prev else 0.0
    lpct = round(((low - prev) / prev) * 100, 2) if prev else 0.0
    return {
        "symbol": sym,
        "price": price,
        "day_high": high,
        "high_pct": hpct,
        "day_low": low,
        "low_pct": lpct,
        "change": chg,
        "pct_change": pct,
    }


def fetch_stock(symbol):
    sym = symbol.replace(".NS", "").replace(".BO", "").strip().upper()
    now = time.time()
    if sym in CACHE and now - CACHE[sym]["t"] < 20:
        return CACHE[sym]["d"]

    errs = []

    # Source 1: yfinance history (no hardcoded URL to break on copy-paste)
    try:
        hist = yf.Ticker(f"{sym}.NS").history(period="5d")
        if not hist.empty:
            latest = hist.iloc[-1]
            prev = hist.iloc[-2]["Close"] if len(hist) >= 2 else latest["Open"]
            data = _format_row(sym, latest["Close"], prev, latest["High"], latest["Low"])
            CACHE[sym] = {"t": now, "d": data}
            return data
        errs.append("YF empty")
    except Exception as e:
        errs.append(f"YF:{e}")

    # Source 2: Google Finance fallback
    try:
        g_url = "https://google.com" + sym + ":NSE"
        resp = requests.get(g_url, headers=HEADERS, timeout=6)
        m_p = re.search(r'data-last-price="([0-9.]+)"', resp.text)
        m_c = re.search(r'Previous close</div><div[^>]*>₹?([0-9,.]+)', resp.text)
        if m_p:
            price = float(m_p.group(1))
            prev = float(m_c.group(1).replace(",", "")) if m_c else price
            data = _format_row(sym, price, prev, price, price)
            CACHE[sym] = {"t": now, "d": data}
            return data
        errs.append(f"Google HTTP {resp.status_code}")
    except Exception as e:
        errs.append(f"Google:{e}")

    logging.error(f"{sym} failed -> {' | '.join(errs)}")
    data = {
        "symbol": sym,
        "price": "N/A",
        "day_high": "N/A",
        "high_pct": 0,
        "day_low": "N/A",
        "low_pct": 0,
        "change": 0,
        "pct_change": 0,
    }
    CACHE[sym] = {"t": now, "d": data}
    return data


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/prices", methods=["POST"])
def api_prices():
    symbols = request.json.get("symbols", [])
    with ThreadPoolExecutor(max_workers=6) as ex:
        results = list(ex.map(fetch_stock, symbols))
    return jsonify(results)


@app.route("/api/parse-excel", methods=["POST"])
def parse_excel():
    file = request.files.get("file")
    if not file:
        return jsonify({"symbols": []}), 400
    try:
        wb = openpyxl.load_workbook(file, data_only=True)
        syms = []
        for row in wb.active.iter_rows(values_only=True):
            if not row:
                continue
            first_cell = next(iter(row), None)
            if first_cell:
                s = str(first_cell).strip().upper().replace(".NS", "").replace(".BO", "")
                if s and s not in ("SYMBOL", "SYMBOLS", "STOCK", "TICKER", "NAME"):
                    syms.append(s)
        return jsonify({"symbols": list(dict.fromkeys(syms))})
    except Exception as e:
        logging.error(f"Excel error -> {e}")
        return jsonify({"symbols": [], "error": str(e)}), 400


@app.route("/logs")
def view_logs():
    if not os.path.exists(LOG_FILE):
        return "<pre>No errors logged yet.</pre>"
    with open(LOG_FILE, "r", encoding="utf-8") as f:
        lines = f.readlines()[-100:]
    return f"<pre>{''.join(lines) or 'Log file is empty.'}</pre>"


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
    
