import csv
import io
import os
import time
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
    "Accept": "text/csv,application/json,text/plain,*/*",
    "Referer": "https://nseindia.com",
})

ALL_SYMBOLS = []
SYM_TIME = 0
PRICE_CACHE = {}

FALLBACK_SYMBOLS = [
    "HDFCBANK", "KOTAKBANK", "PNB", "HINDALCO", "BEL", "KALYANKJIL", "IIFL",
    "POWERGRID", "TATASTEEL", "ITC", "WIPRO", "INDHOTEL", "HINDPETRO", "MARICO",
    "CANBK", "UPL", "NTPC", "ONGC", "UNIONBANK", "MAXHEALTH", "MOTHERSON",
    "DLF", "BHEL", "HFCL", "VEDL", "BANKINDIA", "ADANIPOWER", "ASHOKLEY",
    "JIOFIN", "IOC", "BPCL", "NYKAA", "INDUSTOWER", "CGPOWER", "VBL", "LICI",
    "COALINDIA", "HINDCOPPER", "FEDERALBNK", "NATIONALUM", "POLICYBZR", "INDIANB",
    "RVNL", "HDFCLIFE", "KPIGREEN", "PFC", "PETRONET", "IREDA", "TATAPOWER",
    "BANDHANBNK", "EXIDEIND", "RECLTD", "SONACOMS", "GAIL", "INDUSINDBK",
    "OIL", "WELSPUNLIV", "HINDZINC", "JUBLFOOD", "TITAGARH", "AMBUJACEM",
    "GRANULES", "PATANJALI", "SWIGGY", "MRPL", "AVANTIFEED", "ANANTRAJ",
    "IRCON", "LTF", "WHIRLPOOL", "DABUR", "HUDCO", "ANGELONE", "ENGINERSIN",
    "APOLLOTYRE", "CAMS", "MANAPPURAM", "RKFORGE", "HSCL", "ASTERDM", "SAIL",
    "GODREJCP", "JYOTHYLAB", "RBLBANK", "LICHSGFIN", "NATCOPHARM", "IXIGO",
    "KTKBANK", "REDINGTON", "SBICARD", "JSWENERGY", "AUBANK", "BSOFT", "NCC",
    "RAILTEL", "KARURVYSYA", "IRCTC", "HONASA", "KPITTECH", "BIOCON",
    "GMDCLTD", "NEWGEN", "TATACHEM", "ITCHOTELS", "BERGEPAINT", "RITES",
    "JSWINFRA", "FORTIS", "CROMPTON", "ABCAPITAL", "PREMIERENE", "GRAPHITE",
    "DCBBANK", "TATATECH", "SCI", "GODREJIND", "AARTIIND", "IEX", "PRAJIND",
    "JKTYRE", "INOXGREEN", "CESC", "GSFC", "CHAMBLFERT", "TEJASNET", "NLCINDIA",
    "SAREGAMA", "PGEL", "TEXRAIL", "SONATSOFTW", "STARHEALTH", "ZAGGLE",
    "MOIL", "KFINTECH", "MINDACORP", "KIMS", "POONAWALLA", "MIDHANI",
    "SPMLINFRA", "CUB", "EMAMILTD", "JINDALSAW", "FSL", "AWL", "CONCOR",
    "TANLA", "LEMONTREE", "SENCO", "PCBL", "KEC", "MARKSANS", "VGUARD",
    "ATGL", "IDEAFORGE", "ORIENTELEC", "INTELLECT", "ZENSARTECH", "HAPPSTMNDS",
    "DELHIVERY", "EPL", "FIVESTAR", "GOLDIAM", "SAKUMA", "SAKSOFT", "QUICKHEAL",
    "NIITMTS", "SHK", "VIKRAMSOLR", "YOGI", "ARFIN"
]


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
                    from_high = round(day_high - price, 2)
                    from_high_pct = round((from_high / day_high) * 100, 2) if day_high else 0.0

                    row = {
                        "symbol": sym,
                        "price": round(price, 2),
                        "prev_close": round(prev, 2),
                        "change": chg,
                        "pct": pct,
                        "day_high": round(day_high, 2),
                        "day_low": round(day_low, 2),
                        "from_high": from_high,
                        "from_high_pct": from_high_pct,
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
                    "prev_close": 0,
                    "change": 0,
                    "pct": 0,
                    "day_high": 0,
                    "day_low": 0,
                    "from_high": 0,
                    "from_high_pct": 0,
                    "from_low": 0,
                }
        except Exception:
            for sym in to_fetch:
                results_map[sym] = {
                    "symbol": sym,
                    "price": "N/A",
                    "prev_close": 0,
                    "change": 0,
                    "pct": 0,
                    "day_high": 0,
                    "day_low": 0,
                    "from_high": 0,
                    "from_high_pct": 0,
                    "from_low": 0,
                }

    return jsonify([results_map[s] for s in symbols])


@app.route("/api/export-excel", methods=["POST"])
def api_export_excel():
    rows = (request.json or {}).get("rows", [])
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "NSE Filtered Stocks"
    ws.append([
        "Symbol", "Live Price", "Value Diff (₹)", "Change %",
        "Day High", "High - Curr (₹)", "High Curr Avg (%)",
        "Day Low", "Curr - Low (₹)", "Allowed ±₹ (5% Scale)"
    ])
    for r in rows:
        price = float(r.get("price", 0) or 0)
        allowed_diff = round(price * 0.05, 2)
        ws.append([
            r.get("symbol", ""),
            r.get("price", ""),
            r.get("change", 0),
            r.get("pct", 0),
            r.get("day_high", ""),
            r.get("from_high", 0),
            r.get("from_high_pct", 0),
            r.get("day_low", ""),
            r.get("from_low", 0),
            allowed_diff,
        ])
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return send_file(
        buf,
        as_attachment=True,
        download_name="nse_filtered_watchlist.xlsx",
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
    
