import csv
import io
import time
import requests
import yfinance as yf
from flask import Flask, render_template, jsonify, request

app = Flask(__name__)

SESSION = requests.Session()
SESSION.headers.update({
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
})

ALL_SYMBOLS = []
SYM_TIME = 0
PRICE_CACHE = {}

def get_all_nse_symbols():
    global ALL_SYMBOLS, SYM_TIME
    if ALL_SYMBOLS and time.time() - SYM_TIME < 86400:
        return ALL_SYMBOLS
    try:
        url = "https://nseindia.com" + "/content/equities/EQUITY_L.csv"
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

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/api/symbols")
def api_symbols():
    return jsonify(get_all_nse_symbols())

@app.route("/api/prices", methods=["POST"])
def api_prices():
    symbols = [s.strip().upper() for s in (request.json or {}).get("symbols", []) if s.strip()]
    now = time.time()
    out = {}
    to_fetch = []

    for sym in symbols:
        if sym in PRICE_CACHE and now - PRICE_CACHE[sym]["t"] < 45:
            out[sym] = PRICE_CACHE[sym]["d"]
        else:
            to_fetch.append(sym)

    if to_fetch:
        tickers = " ".join(f"{s}.NS" for s in to_fetch)
        try:
            df = yf.download(tickers, period="2d", interval="1d", group_by="ticker", progress=False, threads=True)
            for sym in to_fetch:
                try:
                    sub = df[f"{sym}.NS"] if len(to_fetch) > 1 else df
                    closes = sub["Close"].dropna()
                    if len(closes) >= 1:
                        price = float(closes.iloc[-1])
                        prev = float(closes.iloc[-2]) if len(closes) >= 2 else price
                        day_high = float(sub["High"].dropna().iloc[-1])
                        day_low = float(sub["Low"].dropna().iloc[-1])
                        chg = round(price - prev, 2)
                        pct = round((chg / prev) * 100, 2) if prev else 0.0
                        from_high = round(day_high - price, 2)
                        from_low = round(price - day_low, 2)
                        row = {
                            "symbol": sym,
                            "price": round(price, 2),
                            "change": chg,
                            "pct": pct,
                            "day_high": round(day_high, 2),
                            "day_low": round(day_low, 2),
                            "from_high": from_high,
                            "from_low": from_low,
                        }
                    else:
                        row = {"symbol": sym, "price": "N/A", "change": 0, "pct": 0, "from_high": 0, "from_low": 0}
                except Exception:
                    row = {"symbol": sym, "price": "N/A", "change": 0, "pct": 0, "from_high": 0, "from_low": 0}
                PRICE_CACHE[sym] = {"t": now, "d": row}
                out[sym] = row
        except Exception:
            for sym in to_fetch:
                out[sym] = {"symbol": sym, "price": "N/A", "change": 0, "pct": 0, "from_high": 0, "from_low": 0}

    return jsonify([out[s] for s in symbols])

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
    
