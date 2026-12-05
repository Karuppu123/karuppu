import time
import requests
import yfinance as yf
from concurrent.futures import ThreadPoolExecutor
from flask import Flask, render_template, jsonify, request

app = Flask(__name__)

SESSION = requests.Session()
SESSION.headers.update({
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Referer": "https://nseindia.com",
})

CACHE = {}

def _from_yfinance(sym):
    t = yf.Ticker(f"{sym}.NS")
    info = t.fast_info
    price = getattr(info, "last_price", None)
    prev = getattr(info, "previous_close", None)
    if price is None:
        hist = t.history(period="2d")
        if hist.empty:
            return None
        price = float(hist["Close"].iloc[-1])
        prev = float(hist["Close"].iloc[-2]) if len(hist) > 1 else price
    prev = float(prev or price)
    price = float(price)
    chg = round(price - prev, 2)
    pct = round((chg / prev) * 100, 2) if prev else 0.0
    return {"symbol": sym, "price": round(price, 2), "change": chg, "pct": pct}

def _from_yahoo_http(sym):
    url = "https://yahoo.com" + sym + ".NS?interval=1d&range=1d"
    r = SESSION.get(url, timeout=5)
    if r.status_code != 200:
        return None
    res = r.json().get("chart", {}).get("result")
    if not res:
        return None
    meta = res[0].get("meta", {})
    price = meta.get("regularMarketPrice")
    if price is None:
        return None
    prev = meta.get("chartPreviousClose") or meta.get("previousClose") or price
    chg = round(float(price) - float(prev), 2)
    pct = round((chg / float(prev)) * 100, 2) if prev else 0.0
    return {"symbol": sym, "price": round(float(price), 2), "change": chg, "pct": pct}

def get_quote(symbol):
    sym = symbol.replace(".NS", "").strip().upper()
    now = time.time()
    if sym in CACHE and now - CACHE[sym]["t"] < 30:
        return CACHE[sym]["d"]

    data = None
    for fn in (_from_yfinance, _from_yahoo_http):
        try:
            data = fn(sym)
            if data:
                break
        except Exception:
            pass

    if not data:
        data = {"symbol": sym, "price": "N/A", "change": 0, "pct": 0}
    CACHE[sym] = {"t": now, "d": data}
    return data

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/api/prices", methods=["POST"])
def prices():
    symbols = (request.json or {}).get("symbols", [])
    with ThreadPoolExecutor(max_workers=4) as ex:
        out = list(ex.map(get_quote, symbols))
    return jsonify(out)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
    
