import os
import re
import time
import logging
from concurrent.futures import ThreadPoolExecutor
import requests
from requests.adapters import HTTPAdapter
import openpyxl
from flask import Flask, render_template, jsonify, request

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOG_FILE = "/tmp/error.log" if os.environ.get("VERCEL") else os.path.join(BASE_DIR, "error.log")

logging.basicConfig(
    filename=LOG_FILE,
    level=logging.ERROR,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)

app = Flask(__name__, template_folder=os.path.join(BASE_DIR, "templates"))

SESSION = requests.Session()
SESSION.headers.update({
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "application/json,text/html,*/*",
    "Accept-Language": "en-US,en;q=0.9",
})
ADAPTER = HTTPAdapter(pool_connections=30, pool_maxsize=30)
SESSION.mount("https://", ADAPTER)

CACHE = {}
IGNORE_WORDS = {"SYMBOL", "SYMBOLS", "STOCK", "STOCKS", "TICKER", "NAME", "COMPANY", "SR", "NO", "S.NO", "SL"}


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


def _fetch_yahoo(sym):
    url = f"https://yahoo.com{sym}.NS?interval=1d&range=1d"
    resp = SESSION.get(url, timeout=5)
    if resp.status_code != 200:
        return None
    result = resp.json().get("chart", {}).get("result")
    if not result:
        return None
    meta = result[0].get("meta", {})
    price = meta.get("regularMarketPrice")
    if price is None:
        return None
    prev = meta.get("chartPreviousClose") or meta.get("previousClose") or price
    high = meta.get("regularMarketDayHigh") or price
    low = meta.get("regularMarketDayLow") or price
    return _format_row(sym, price, prev, high, low)


def _fetch_google(sym):
    g_url = f"https://google.com{sym}:NSE"
    resp = SESSION.get(g_url, timeout=5)
    m_p = re.search(r'data-last-price="([0-9.]+)"', resp.text)
    if not m_p:
        return None
    price = float(m_p.group(1))
    m_c = re.search(r'Previous close</div><div[^>]*>₹?([0-9,.]+)', resp.text)
    prev = float(m_c.group(1).replace(",", "")) if m_c else price
    m_r = re.search(r'Day range</div><div[^>]*>₹?([0-9,.]+)\s*-\s*₹?([0-9,.]+)', resp.text)
    if m_r:
        low = float(m_r.group(1).replace(",", ""))
        high = float(m_r.group(2).replace(",", ""))
    else:
        low, high = price, price
    return _format_row(sym, price, prev, high, low)


def fetch_stock(symbol):
    sym = symbol.replace(".NS", "").strip().upper()
    now = time.time()
    if sym in CACHE and now - CACHE[sym]["t"] < 55:
        return CACHE[sym]["d"]

    for fetcher in (_fetch_yahoo, _fetch_google):
        try:
            data = fetcher(sym)
            if data:
                CACHE[sym] = {"t": now, "d": data}
                return data
        except Exception as e:
            logging.error(f"{sym} failed -> {fetcher.__name__}: {e}")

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
    symbols = (request.json or {}).get("symbols", [])
    if not symbols:
        return jsonify([])
    with ThreadPoolExecutor(max_workers=10) as ex:
        results = list(ex.map(fetch_stock, symbols))
    return jsonify(results)


@app.route("/api/parse-excel", methods=["POST"])
def parse_excel():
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
                    if re.match(r'^[A-Z][A-Z0-9&-]{1,19}$', s) and s not in IGNORE_WORDS:
                        syms.append(s)
                        break
        wb.close()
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
    
