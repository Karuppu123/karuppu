import os
import time
import logging
from concurrent.futures import ThreadPoolExecutor
import requests
import openpyxl
from flask import Flask, render_template, jsonify, request

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOG_FILE = os.path.join(BASE_DIR, "error.log")

# Configure error logging to error.log in the same folder
logging.basicConfig(
    filename=LOG_FILE,
    level=logging.ERROR,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)

app = Flask(__name__, template_folder=os.path.join(BASE_DIR, "templates"))

HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
CACHE = {}


def fetch_stock(symbol):
    sym = symbol.replace(".NS", "").replace(".BO", "").strip().upper()
    now = time.time()
    if sym in CACHE and now - CACHE[sym]["t"] < 15:
        return CACHE[sym]["d"]

    url = f"https://yahoo.com{sym}.NS?interval=1d&range=2d"
    try:
        resp = requests.get(url, headers=HEADERS, timeout=6)
        if resp.status_code != 200:
            raise ValueError(f"HTTP {resp.status_code}: {resp.text[:150]}")

        r = resp.json()
        res_list = r["chart"]["result"]
        if not res_list:
            raise ValueError(f"Empty result: {r['chart'].get('error')}")

        meta = res_list[0]["meta"]
        price = round(float(meta["regularMarketPrice"]), 2)
        prev = round(float(meta.get("chartPreviousClose", price)), 2)
        high = round(float(meta.get("regularMarketDayHigh", price)), 2)
        low = round(float(meta.get("regularMarketDayLow", price)), 2)
        chg = round(price - prev, 2)
        pct = round((chg / prev) * 100, 2) if prev else 0.0
        hpct = round(((high - prev) / prev) * 100, 2) if prev else 0.0
        lpct = round(((low - prev) / prev) * 100, 2) if prev else 0.0

        data = {
            "symbol": sym, "price": price, "day_high": high, "high_pct": hpct,
            "day_low": low, "low_pct": lpct, "change": chg, "pct_change": pct
        }
    except Exception as e:
        logging.error(f"Failed fetching {sym}.NS -> {e}")
        data = {
            "symbol": sym, "price": "N/A", "day_high": "N/A", "high_pct": 0,
            "day_low": "N/A", "low_pct": 0, "change": 0, "pct_change": 0
        }

    CACHE[sym] = {"t": now, "d": data}
    return data


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/prices", methods=["POST"])
def api_prices():
    symbols = request.json.get("symbols", [])
    with ThreadPoolExecutor(max_workers=10) as ex:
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
            if row and row[0]:
                s = str(row[0]).strip().upper().replace(".NS", "").replace(".BO", "")
                if s and s not in ("SYMBOL", "SYMBOLS", "STOCK", "TICKER", "NAME"):
                    syms.append(s)
        return jsonify({"symbols": list(dict.fromkeys(syms))})
    except Exception as e:
        logging.error(f"Excel upload error -> {e}")
        return jsonify({"symbols": [], "error": str(e)}), 400


@app.route("/logs")
def view_logs():
    if not os.path.exists(LOG_FILE):
        return "<pre>No errors logged yet.</pre>"
    with open(LOG_FILE, "r", encoding="utf-8") as f:
        lines = f.readlines()[-100:]  # Show latest 100 error lines
    return f"<pre>{''.join(lines) or 'Log file is empty.'}</pre>"


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
    
