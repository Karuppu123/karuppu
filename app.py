import time
import requests
from concurrent.futures import ThreadPoolExecutor
from flask import Flask, render_template, jsonify, request

app = Flask(__name__)

NSE_SESSION = requests.Session()
NSE_SESSION.headers.update({
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "en-US,en;q=0.9",
    "Referer": "https://nseindia.com",
})

CACHE = {}
COOKIE_TIME = 0

def _refresh_nse_cookies():
    global COOKIE_TIME
    if time.time() - COOKIE_TIME < 240:
        return
    try:
        NSE_SESSION.get("https://nseindia.com", timeout=5)
        COOKIE_TIME = time.time()
    except Exception:
        pass

def _from_nse(sym):
    _refresh_nse_cookies()
    url = f"https://nseindia.com{sym}"
    r = NSE_SESSION.get(url, timeout=5)
    if r.status_code != 200:
        return None
    pinfo = r.json().get("priceInfo", {})
    price = pinfo.get("lastPrice")
    if price is None:
        return None
    chg = round(float(pinfo.get("change", 0)), 2)
    pct = round(float(pinfo.get("pChange", 0)), 2)
    return {"symbol": sym, "price": round(float(price), 2), "change": chg, "pct": pct}

def _from_yahoo(sym):
    url = f"https://yahoo.com{sym}.NS?interval=1d&range=1d"
    r = NSE_SESSION.get(url, timeout=5)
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
    for fn in (_from_nse, _from_yahoo):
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
    with ThreadPoolExecutor(max_workers=6) as ex:
        out = list(ex.map(get_quote, symbols))
    return jsonify(out)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
    
