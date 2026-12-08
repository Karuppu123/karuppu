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
    "SHALPAINTS", "TATASTEEL", "GOLDBEES", "SILVERBEES", "GROWW", "MEESHO",
    "BIKEWO", "CROMPTON", "BANKBARODA", "WIPRO", "ADANIPOWER", "KITEX",
    "MANAPPURAM", "MAHACOAL", "SURAKSHA", "MARSONS", "URBANCO", "SWIGGY",
    "BPCL", "ITC", "VEDL", "CANBK", "CUB", "PNB", "SHIPROCKET", "TMPV",
    "IEX", "PINELABS", "SAIL", "BLSPOLY", "WELSPUNLIV", "JIOFIN", "IOC",
    "AEQUS", "HUBTOWN", "CMPDI", "GAIL", "ASHOKLEY", "SAMMAANCAP", "BLS",
    "EXICOM", "HDFCGOLD", "ITCHOTELS", "ONGC", "GOLDIETF", "ZETWERK", "ITI",
    "FOODLINK", "POWERGRID", "PPLPHARMA", "SILVERIETF", "AFCONS", "BSOFT",
    "GOLD1", "RVNL", "MOTHERSON", "BANKINDIA", "SHRINGARMS", "PWL",
    "SKMEGGPROD", "STEAMHOUSE", "HDFCSILVER", "MOSCHIP", "SAMBHV", "NELCAST",
    "CMSINFO", "VEEGALAND", "REFEX", "UNIONBANK", "BELRISE", "IREDA",
    "JSWCEMENT", "JWL", "HFCL", "NDLVENTURE", "RECLTD", "MRPL", "VIYASH",
    "KEC", "BANDHANBNK", "QUICKHEAL", "FIRSTCRY", "FSL", "ARFIN", "SBIGOLD",
    "DCBBANK", "LTF", "SPARC", "RAILTEL", "HINDOILEXP", "KECL", "SKYWAYS",
    "TRIVENI", "TIMETECHNO", "SUKHJITS", "BEPL", "VIPIND", "SBISILVER",
    "AVANTEL", "SILVER", "DECNGOLD", "SCI", "J&KBANK", "FILATEX", "RBMINFRA",
    "MANAKCOAT", "RMC", "MEDIASSIST", "V2RETAIL", "LEMONTREE", "IOLCP",
    "AEROPLANE", "XTRANET", "SHANTIGOLD", "VIKRAMSOLR", "SONATSOFTW",
    "HEROMOTORS", "GLASSWALL", "CESC", "HUDCO", "STALLION", "CASTROLIND",
    "EMMVEE", "GUJENERGY", "TFCILTD", "ORIANA", "INDOCO", "JAMNAAUTO",
    "COMSYN", "HALDYNGL", "GAJA", "ARIS", "MARKSANS", "MOIL", "GMRAIRPORT",
    "GENUSPOWER", "PFOCUS", "GPIL", "LEAPIND", "MBAPL", "IVALUE", "PCBL",
    "MKJEWELS", "MANOMAY", "KRT", "INDIGRID", "LXCHEM", "PRAJIND",
    "INOXGREEN", "RAIN", "GOLDAXIS", "SPORTKING", "APTUS", "DHAMPURSUG",
    "FINOPB", "MUFIN", "TEXRAIL", "EDELWEISS", "THOMASCOOK", "NIACL", "IRCON",
    "GOCOLORS", "SONA", "KROSS", "EIHAHOTELS", "OSWALPUMPS", "SHALBY",
    "CSBBANK", "GPPL", "SAKSOFT", "RESPONIND", "PARADEEP", "NCC", "SILVERAG",
    "ARMEE", "MOBIKWIK", "IONEXCHANG", "KKJEWELS", "PTC", "DEEPA", "KPEL",
    "WALCHANNAG", "SWSOLAR", "CGCL", "INDIAGLYCO", "JYOTHYLAB", "JINDALSAW",
    "PRINCEPIPE", "JAGSNPHARM", "JAYBARMARU", "ROLEXRINGS", "HINDWAREAP",
    "JAYKAY", "REDTAPE", "RAJPUTANA", "RSL", "JMFINANCIL", "AWL", "JKSHAH",
    "M&MFIN", "GARUDA", "CANHLIFE", "HGSINDIALT", "DBOL", "CHEMPLASTS",
    "NORTHARC", "SILVERBETA", "ASHOKA", "NXST", "PATELRMART", "CAMPUS",
    "SENCO", "GOLDETF", "IGL", "ZAGGLE", "TECHERA", "PACEDIGITK", "EMIL",
    "IXIGO", "AJMERA", "TVSSCS", "CRYSTALCP", "KOPRAN", "MVGJL", "GOLDBETA",
    "SAMHI", "DAMCAPITAL", "GSFC", "MBEL", "BLSE", "BAGMANE", "PNCINFRA",
    "DCXINDIA", "BECTORFOOD", "GENESYS", "KRISHANA", "RUNWALENTR", "SWANCORP",
    "RITES", "KMCSHIL", "SATIN", "RELAXO", "CANTABIL", "VARMORA", "UDS",
    "IRMENERGY", "AFFORDABLE", "NLCINDIA", "RALLIS", "GOLDIAM", "RCF",
    "CRAMC", "SUPREMEPWR", "DEVYANI", "DENTA", "AWFIS", "EIEL", "VINCOFE",
    "FUSION", "KANSAINER", "TNPETRO", "SPMLINFRA", "GANDHAR", "LOTUSDEV",
    "SILVERAXIS", "LASERPOWER", "DCAL", "ESILVER", "ADROITIND", "RITCO",
    "BAJAJELEC", "SWASTIKAIN", "KNACK", "KNAGRI", "EPACK", "PARKHOSPS",
    "LIKHITHA", "STARCEMENT", "FUSIONCX", "TGVSL", "ORIENTELEC", "FELIX",
    "APEXECO", "CCAVENUE", "ENNATURE", "FEDFINA", "VAIBHAVGBL", "GHCLTEXTIL",
    "JAINREC", "BHARATWIRE", "GKSL", "SULA", "FINPIPE", "SURYAROSNI",
    "HEMIPROP", "BOMDYEING", "MLKFOOD", "SURYODAY", "CYBERTECH", "BAJAJST",
    "PENIND", "INDOAMIN", "APRAMEYA", "RIIT", "20MICRONS", "HIKAL", "RELIGARE",
    "HEIDELBERG", "TAC", "JMA", "KNRCON", "SLONE", "CSLFINANCE", "JUNIPER",
    "CUBEXTUB", "MAFATIND", "GREENLAM", "GOPAL", "PRAKASH", "MAHLIFE",
    "SHAREINDIA", "GGBL", "AURUM", "LATENTVIEW", "SANDUMA", "CUBEINVIT",
    "MASFIN", "INDUSINVIT", "SHANKARA", "RBZJEWEL", "BIRLACABLE", "MARKOLINES",
    "TARC", "NOCIL", "VRAJ", "EPL", "BHAGCHEM", "ELLEN", "KSOLVES", "GODIGIT",
    "NCLIND", "DOLLAR", "JNPR", "BALMLAWRIE", "ALEMBICLTD", "APEX", "GULPOLY",
    "SOLARWORLD", "SHK", "STYL", "GPTINFRA", "KOTIC", "MOSILVER", "SEKURITIND",
    "INDOFARM", "NAHARSPING", "SHIVALIK", "INDIANHUME", "GREENPANEL", "RUPA",
    "RSYSTEMS", "ECOSMOBLTY", "VLSFINANCE", "ORIENTHOT", "PRIORITY", "CRIZAC",
    "VSTIND", "ORBTEXP", "OMPOWER", "GAEL", "ARCIL", "AMANTA", "KRONOX",
    "GERMAN", "ALPHAGEO", "RSWM", "ZIMLAB", "INFOBEAN", "BODALCHEM",
    "BLACKROSE", "AVTNPL", "MUTHOOTMF", "MUKANDLTD", "RELTD", "BSLGOLDETF",
    "JSIPL", "ADVENZYMES", "GOKULAGRO", "RIR", "WINDMACHIN", "BHARATSE",
    "RELCHEMQ", "VNL", "ABCIND", "ARKADE", "SRIT", "TNPL", "GYFTR", "GREENPLY",
    "OCCLLTD", "DDEVPLSTIK", "SAPPHIRE", "DTIL", "TARSONS", "AYE", "QGOLDHALF",
    "MINDTECK", "SPANDANA", "VINYLINDIA", "OMFREIGHT", "MHRIL", "BLUSPRING",
    "IIRM", "ADFFOODS", "SECMARK", "MAKERSL", "ORIENTTECH", "DPWIRES",
    "AYMSYNTEX", "CMRGREEN", "CLSEL", "IKIO", "STERTOOLS", "WAAREEINDO",
    "JSWDULUX", "MANAKSTEEL", "EPACKPEB", "PARKHOTELS", "HPL", "GSPLTRANS",
    "BONDADA", "TANAA", "VETO", "SILVER360", "AEROENTER", "GIPCL", "RGL",
    "NAVNETEDUL", "DBCORP", "EFCIL", "UNIENTER", "SCHAND", "GEMAROMA", "IPL",
    "CAPITALSFB", "CHEMCON", "INNOVISION", "ZODIAC", "POEL", "MUTHOOTCAP",
    "PROSTARM", "BUILDPRO", "LAOPALA", "PRABHA", "TEXINFRA", "TVTODAY",
    "SHAHINVEST", "CAPACITE", "ADVANCE", "MHLXMIRU", "JKIPL", "LICMFGOLD",
    "ORIENTCEM", "SURAJEST", "FABTECH", "NAHARINDUS", "CEWATER", "KHAITANLTD",
    "PODDARMENT", "KSE", "HUHTAMAKI", "LGHL", "GICHSGFIN", "BAJEL", "PURVA",
    "WORTHPERI", "WAKEFIT", "SIMPLEXINF", "HINDADH", "JITFINFRA", "IVZINGOLD",
    "GLOBALVECT", "MOGOLD", "GPTHEALTH", "MEIL", "HERANBA", "NIITMTS", "SAB",
    "SOUTHWEST", "SHRADDHA", "EUROPRATIK", "GLOBAL", "ZUARIIND", "THAKDEV",
    "YOGI", "BAJAJINDEF", "AMNPLST", "UNIVASTU", "CGVAK", "S&SPOWER",
    "KHADIM", "SUPERHOUSE", "OMAXAUTO", "IFGLEXPOR", "TERASOFT", "ROHLTD",
    "NIPPOBATRY", "LAMBODHARA", "FLAIR", "KANPRPLA", "JAYAGROGN", "MANINFRA",
    "ARHAM", "PLATIND", "ALLTIME", "WANBURY", "CPEDU", "SEIL", "UEL", "MAXIND",
    "LORDSCHLO", "GOLDBND", "LCCPROJECT", "ORIRAIL", "STANLEY", "TIRUMALCHM",
    "NACLIND", "BOROSCI", "AAREYDRUGS", "ANANTAM", "PRSMJOHNSN", "GODAVARIB",
    "KCP", "JTEKTINDIA" ]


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


@app.route("/api/export-excel", methods=["POST"])
def api_export_excel():
    rows = (request.json or {}).get("rows", [])
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "NSE Filtered Stocks"
    ws.append([
        "Symbol", "Live Price", "Value Diff", "Change %",
        "Day High", "High - Curr", "Day Low", "Curr - Low"
    ])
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
        download_name="nse_filtered_watchlist.xlsx",
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
    
