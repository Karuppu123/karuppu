import base64
import csv
import io
import os
import time
import requests
import struct
import zlib
from flask import Response
import openpyxl
import yfinance as yf
from flask import Flask, render_template, jsonify, request, send_file, Response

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
    "SHALPAINTS", "TATASTEEL", "ETERNAL", "GOLDBEES", "SILVERBEES", "GROWW",
    "MEESHO", "BIKEWO", "CROMPTON", "BANKBARODA", "WIPRO", "SETL", "CUPID",
    "ADANIPOWER", "KITEX", "ANGELONE", "MANAPPURAM", "APOLLO", "DIACABS",
    "BEL", "MAHACOAL", "SURAKSHA", "MARSONS", "URBANCO", "HINDPETRO",
    "SWIGGY", "HAPPSTMNDS", "BPCL", "SHAKTIPUMP", "ITC", "VEDL", "CANBK",
    "SHADOWFAX", "EMUDHRA", "CUB", "HEGAM", "PNB", "RATNAVEER", "GREAVESCOT",
    "SHIPROCKET", "TMPV", "TMCV", "IEX", "VAML", "PINELABS", "SAIL",
    "BLSPOLY", "BIOCON", "HINDCOPPER", "KARURVYSYA", "BHEL", "WELSPUNLIV",
    "JIOFIN", "IOC", "AEQUS", "HUBTOWN", "CMPDI", "SFCTECH", "GAIL",
    "ASHOKLEY", "SAMMAANCAP", "FEDERALBNK", "BLS", "PATANJALI", "EXICOM",
    "TATAPOWER", "NATIONALUM", "HDFCGOLD", "ITCHOTELS", "JSLL", "ONGC",
    "UTLSOLAR", "GOLDIETF", "ZETWERK", "ITI", "FOODLINK", "POWERGRID",
    "PPLPHARMA", "SILVERIETF", "AFCONS", "BSOFT", "NTPC", "GOLD1", "RVNL",
    "MOTHERSON", "EXIDEIND", "BANKINDIA", "PFC", "SHRINGARMS", "PWL",
    "SKMEGGPROD", "STEAMHOUSE", "HDFCSILVER", "ANANTRAJ", "MIDHANI",
    "MOSCHIP", "SAMBHV", "NELCAST", "CMSINFO", "COALINDIA", "VEEGALAND",
    "TRITURBINE", "MOMSBELIEF", "NYKAA", "REFEX", "INDUSTOWER", "LCL",
    "UNIONBANK", "BELRISE", "LICI", "IREDA", "JSWCEMENT", "OIL", "JWL",
    "HFCL", "NDLVENTURE", "MARINE", "RECLTD", "MRPL", "CONCOR", "REDINGTON",
    "VIYASH", "TARIL", "KEC", "ABCAPITAL", "POWERICA", "BANDHANBNK",
    "QUICKHEAL", "ENGINERSIN", "PDSL", "AGIIL", "FIRSTCRY", "JKTYRE", "FSL",
    "ARFIN", "SBIGOLD", "DCBBANK", "CIEINDIA", "LTF", "VBL", "SPARC",
    "RAILTEL", "HINDOILEXP", "KECL", "NEWGEN", "SKYWAYS", "KARAMTARA",
    "AMBUJACEM", "RBLBANK", "TRIVENI", "TIMETECHNO", "SUKHJITS", "BEPL",
    "IRCTC", "VIPIND", "TEJASNET", "SBISILVER", "AVANTEL", "PETRONET",
    "FIVESTAR", "PARAGMILK", "ACMESOLAR", "SILVER", "TRANSRAILL", "KTKBANK",
    "DECNGOLD", "SCI", "J&KBANK", "POONAWALLA", "MILKYMIST", "RHIM", "DABUR",
    "FILATEX", "RBMINFRA", "MANAKCOAT", "ARVIND", "RMC", "MEDIASSIST",
    "V2RETAIL", "LEMONTREE", "AARTIIND", "IOLCP", "AEROPLANE", "APOLLOTYRE",
    "XTRANET", "SHANTIGOLD", "VRLLOG", "BORORENEW", "INDIACEM", "VIKRAMSOLR",
    "SONATSOFTW", "HEROMOTORS", "GLASSWALL", "CESC", "HUDCO", "STALLION",
    "CASTROLIND", "EMMVEE", "GUJENERGY", "TFCILTD", "BGRENERGY", "GMDCLTD",
    "ORIANA", "SUNFLAG", "JSWINFRA", "INDOCO", "JAMNAAUTO", "COMSYN",
    "HALDYNGL", "DELHIVERY", "UTTAMSUGAR", "GAJA", "ARIS", "MARKSANS", "MOIL",
    "GMRAIRPORT", "GENUSPOWER", "PFOCUS", "GPIL", "LEAPIND", "NRBBEARING",
    "MBAPL", "IVALUE", "BERGEPAINT", "PCBL", "ICICILIFE", "BIRET", "JUBLFOOD",
    "MKJEWELS", "MANOMAY", "KRT", "INDIGRID", "TATACAP", "LALITHAA",
    "LXCHEM", "PRAJIND", "INOXGREEN", "RAIN", "GOLDAXIS", "SPORTKING",
    "TENNIND", "APTUS", "DHAMPURSUG", "JBMA", "EMAMILTD", "FINOPB", "MUFIN",
    "TEXRAIL", "EDELWEISS", "THOMASCOOK", "NIACL", "TRUALT", "KPIGREEN",
    "IRCON", "GOCOLORS", "PANAMAPET", "SONA", "KROSS", "EIHAHOTELS",
    "OSWALPUMPS", "SHALBY", "CSBBANK", "TSFINV", "GPPL", "SAKSOFT",
    "EMBASSY", "NAZARA", "RESPONIND", "MINDSPACE", "PARADEEP", "NCC",
    "SILVERAG", "ARMEE", "MOBIKWIK", "IONEXCHANG", "KKJEWELS", "ELECON",
    "PTC", "THOMASCOTT", "DEEPA", "KPEL", "WALCHANNAG", "SWSOLAR", "CGCL",
    "INDIAGLYCO", "JYOTHYLAB", "EIHOTEL", "JLHL", "JINDALSAW", "SYNGENE",
    "PRINCEPIPE", "SANGHVIMOV", "JAGSNPHARM", "VGUARD", "JAYBARMARU", "KRBL",
    "ROLEXRINGS", "HINDWAREAP", "HDFIRE", "SSWL", "JAYKAY", "REDTAPE",
    "LOKESHMACH", "FDC", "RAJPUTANA", "RSL", "JMFINANCIL", "JSFB", "AWL",
    "JKSHAH", "M&MFIN", "GARUDA", "CANHLIFE", "HGSINDIALT", "DBOL",
    "CHEMPLASTS", "HEXT", "ONWARDTEC", "NORTHARC", "JNKINDIA", "ROSSARI",
    "SILVERBETA", "ASHOKA", "NXST", "PATELRMART", "CAMPUS", "SENCO",
    "GOLDETF", "IGL", "ZAGGLE", "AEGISVOPAK", "TECHERA", "PACEDIGITK",
    "QUADFUTURE", "EMIL", "IXIGO", "AJMERA", "CELLO", "TVSSCS", "CRYSTALCP",
    "CHAMBLFERT", "KOPRAN", "DYCL", "MVGJL", "GOLDBETA", "SAMHI", "DIFFNKG",
    "DAMCAPITAL", "GSFC", "MBEL", "KOLTEPATIL", "BLSE", "MAXVOLT", "BAGMANE",
    "PNCINFRA", "DCXINDIA", "ROUTE", "BECTORFOOD", "GENESYS", "KRISHANA",
    "RUNWALENTR", "SWANCORP", "RITES", "KMCSHIL", "SATIN", "RELAXO",
    "SACHEEROME", "CANTABIL", "VARMORA", "BHAGERIA", "UDS", "IRMENERGY",
    "AFFORDABLE", "SUVEN", "NLCINDIA", "RAMKY", "LTFOODS", "FMGOETZE",
    "RALLIS", "GOLDIAM", "RCF", "CRAMC", "BLEL", "SUPREMEPWR", "DEVYANI",
    "JKPAPER", "DENTA", "AWFIS", "EIEL", "USHAMART", "VINCOFE", "APOLLOPIPE",
    "INDRAMEDCO", "FUSION", "TALBROAUTO", "KANSAINER", "TNPETRO", "MENONBE",
    "POCL", "CEIGALL", "SPMLINFRA", "SIRCA", "GANDHAR", "LOTUSDEV",
    "SILVERAXIS", "LASERPOWER", "DCAL", "ESILVER", "ADROITIND", "RITCO",
    "BAJAJELEC", "SWASTIKAIN", "KIRLFER", "KNACK", "ARTEMISMED", "KNAGRI",
    "EPACK", "SUNTECK", "PARKHOSPS", "MAHLOG", "LIKHITHA", "STARCEMENT",
    "ZYDUSWELL", "FUSIONCX", "GNFC", "PRECWIRE", "TGVSL", "ORIENTELEC",
    "ASIANENE", "DLINKINDIA", "FELIX", "TCIEXP", "APEXECO", "CCAVENUE", "ACI",
    "EMSLIMITED", "ASHAPURMIN", "RAJRATAN", "BOROLTD", "ENNATURE", "FEDFINA",
    "VAIBHAVGBL", "GHCLTEXTIL", "JAINREC", "HERITGFOOD", "BHARATWIRE", "GKSL",
    "SULA", "KISSHT", "FINPIPE", "BAJAJCON", "IIFLCAPS", "SURYAROSNI",
    "BFINVEST", "HEMIPROP", "SARDAEN", "REPCOHOME", "BOMDYEING", "HGINFRA",
    "MLKFOOD", "SURYODAY", "CYBERTECH", "BAJAJST", "GICRE", "PENIND",
    "INDOAMIN", "APRAMEYA", "HARSHA", "RIIT", "20MICRONS", "HIKAL",
    "RELIGARE", "HEIDELBERG", "PICCADIL", "GHCL", "TAC", "JMA", "KNRCON",
    "SLONE", "ORIENTCABL", "CSLFINANCE", "VIMTALABS", "ATULAUTO", "JUNIPER",
    "SUMICHEM", "CUBEXTUB", "MAFATIND", "GREENLAM", "GOPAL", "PRAKASH",
    "MAHLIFE", "SHAREINDIA", "GGBL", "EVEREADY", "AURUM", "MODIS",
    "LATENTVIEW", "QUESS", "SHREEPUSHK", "SANDUMA", "CUBEINVIT", "MASFIN",
    "IGARASHI", "INDUSINVIT", "SHANKARA", "RBZJEWEL", "BIRLACABLE",
    "PANACEABIO", "MARKOLINES", "TARC", "NOCIL", "VRAJ", "EPL", "TIPSFILMS",
    "BHAGCHEM", "ELLEN", "ELEVATE", "KSOLVES", "GODIGIT", "NCLIND",
    "MOLDTKPAC", "DOLLAR", "JNPR", "STEELCAS", "BALMLAWRIE", "ALEMBICLTD",
    "APEX", "SAATVIKGL", "INTERARCH", "GULPOLY", "SOLARWORLD", "SHK", "STYL",
    "GPTINFRA", "INFINIUM", "KOTIC", "MOSILVER", "SEKURITIND", "INDOFARM",
    "NAHARSPING", "SHIVALIK", "INDIANHUME", "GREENPANEL", "RUPA", "RSYSTEMS",
    "ECOSMOBLTY", "VESUVIUS", "VSSL", "AADHARHFC", "VLSFINANCE", "AARTIDRUGS",
    "ORIENTHOT", "PRIORITY", "CRIZAC", "BAJAJHCARE", "VSTIND", "NUVOCO",
    "ORBTEXP", "OMPOWER", "ARVINDFASN", "GAEL", "ARCIL", "AMANTA",
    "KIRIINDUS", "MONTECARLO", "KRONOX", "SALZERELEC", "GERMAN", "ALPHAGEO",
    "AWHCL", "RSWM", "ZIMLAB", "INFOBEAN", "STUDDS", "SRM", "BODALCHEM",
    "BLACKROSE", "AVTNPL", "PERNIASPOP", "MUTHOOTMF", "CENTENKA", "MUKANDLTD",
    "RELTD", "BSLGOLDETF", "JSIPL", "ADVENZYMES", "GOKULAGRO", "RIR",
    "WINDMACHIN", "BHARATSE", "RELCHEMQ", "VNL", "ABCIND", "ARKADE", "SRIT",
    "TNPL", "GYFTR", "GREENPLY", "OCCLLTD", "DDEVPLSTIK", "SAPPHIRE", "PML",
    "DTIL", "TARSONS", "AYE", "MBECL", "SANDHAR", "QGOLDHALF", "MINDTECK",
    "SPANDANA", "VINYLINDIA", "OMFREIGHT", "MHRIL", "DBL", "BLUSPRING",
    "IIRM", "ADFFOODS", "SECMARK", "HITECHCORP", "5PAISA", "MANYAVAR",
    "TVSELECT", "ARSSBL", "MAKERSL", "ORIENTTECH", "DPWIRES", "MONARCH",
    "AYMSYNTEX", "CMRGREEN", "CLSEL", "IKIO", "SILINV", "STERTOOLS", "TAJGVK",
    "WAAREEINDO", "JSWDULUX", "MANAKSTEEL", "EPACKPEB", "PARKHOTELS", "HPL",
    "GSPLTRANS", "BONDADA", "TANAA", "VETO", "SILVER360", "AEROENTER",
    "GUJTHEM", "GIPCL", "MPIMANIPAL", "RGL", "HLEGLAS", "NAVNETEDUL",
    "DBCORP", "ASHIANA", "EFCIL", "UNIENTER", "SCHAND", "GEMAROMA", "MMP",
    "HARIOMPIPE", "ASAL", "IPL", "CAPITALSFB", "CHEMCON", "HGS",
    "INNOVISION", "MAHSEAMLES", "ZODIAC", "POEL", "MUTHOOTCAP", "BFUTILITIE",
    "PROSTARM", "BUILDPRO", "FERMENTA", "LAOPALA", "PRABHA", "JARO",
    "LANDMARK", "TEXINFRA", "TVTODAY", "EUREKAFORB", "SHAHINVEST",
    "VALIANTORG", "SHERVANI", "CAPACITE", "ADVANCE", "MHLXMIRU", "JKIPL",
    "JKIL", "LICMFGOLD", "ORIENTCEM", "SURAJEST", "FABTECH", "NAHARINDUS",
    "INDSWFTLAB", "WPIL", "CEWATER", "KHAITANLTD", "DHABRIYA", "WONDERLA",
    "PODDARMENT", "KSE", "INDOBORAX", "SIS", "HUHTAMAKI", "LGHL", "GUFICBIO",
    "GICHSGFIN", "BAJEL", "PURVA", "RAMCOIND", "ITL", "WORTHPERI", "WAKEFIT",
    "SIMPLEXINF", "HINDADH", "JITFINFRA", "SUPRAJIT", "IVZINGOLD",
    "MARATHON", "KIOCL", "GLOBALVECT", "RAMBHAJO", "MOGOLD", "GPTHEALTH",
    "ECORECO", "MEIL", "HERANBA", "ONEGLOBAL", "HINDCOMPOS", "NIITMTS", "SAB",
    "SOUTHWEST", "SHRADDHA", "KLBRENG-B", "EUROPRATIK", "GLOBAL", "ZUARIIND",
    "THAKDEV", "YOGI", "BAJAJINDEF", "AMNPLST", "UNIVASTU", "CGVAK",
    "S&SPOWER", "KHADIM", "SUPERHOUSE", "BRAHMVIRAT", "OMAXAUTO", "KKCL",
    "UNITEDTEA", "ASHIKAG", "IFGLEXPOR", "ASAHISONG", "MAMATA", "PRIMESECU",
    "TERASOFT", "ROHLTD", "NIPPOBATRY", "LAMBODHARA", "FLAIR", "KANPRPLA",
    "JAYAGROGN", "MANINFRA", "ARHAM", "PLATIND", "ALLTIME", "WANBURY",
    "CPEDU", "SEIL", "UEL", "MAXIND", "LORDSCHLO", "GOLDBND", "LCCPROJECT",
    "ORIRAIL", "STANLEY", "TIRUMALCHM", "NACLIND", "BOROSCI", "AAREYDRUGS",
    "ANANTAM", "PRSMJOHNSN", "GODAVARIB", "KCP", "JTEKTINDIA""MATANGI","MAHABANK",
    "SHUKRAMED","C2C","BI","NRL","KALAMANDIR","PRAMODINI","PHANTOMFX","ARABIAN","KARNIKA",
    "SYSTANGO","PRECAM"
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


@app.route("/api/export", methods=["POST"])
def api_export():
    payload = request.get_json(silent=True) or {}
    rows = payload.get("stocks", [])

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "NSE Screener"
    ws.append(["Symbol", "Live Price (INR)", "Value Diff", "Change (%)", "Day High", "Day Low"])

    for item in rows:
        ws.append([
            item.get("symbol", ""),
            item.get("price", ""),
            item.get("change", ""),
            item.get("pct_change", ""),
            item.get("high", ""),
            item.get("low", ""),
        ])

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)

    return send_file(
        buf,
        as_attachment=True,
        download_name="NSE_Live_Screener.xlsx",
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    




def make_png(size):
    # Generates a solid #0f172a dark-slate PNG with a #38bdf8 sky-blue inner square
    bg = b"\x0f\x17\x2a\xff"
    fg = b"\x38\xbd\xf8\xff"
    margin = size // 4
    rows = []
    for y in range(size):
        row = bytearray(b"\x00")
        for x in range(size):
            if margin <= x < size - margin and margin <= y < size - margin:
                row.extend(fg)
            else:
                row.extend(bg)
        rows.append(bytes(row))
    raw = b"".join(rows)

    def chunk(tag, data):
        return struct.pack("!I", len(data)) + tag + data + struct.pack("!I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack("!IIBBBBB", size, size, 8, 6, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")

@app.route("/icon-192.png")
def icon_192():
    return Response(make_png(192), mimetype="image/png")

@app.route("/icon-512.png")
def icon_512():
    return Response(make_png(512), mimetype="image/png")

@app.route("/manifest.json")
def manifest():
    return jsonify({
        "id": "/",
        "name": "NSE Live Watchlist",
        "short_name": "NSE Watchlist",
        "description": "Real-time NSE & BSE stock watchlist and portfolio tracker",
        "start_url": "/",
        "display": "standalone",
        "background_color": "#0f172a",
        "theme_color": "#0f172a",
        "orientation": "portrait",
        "icons": [
            {
                "src": "/icon-192.png",
                "sizes": "192x192",
                "type": "image/png",
                "purpose": "any"
            },
            {
                "src": "/icon-512.png",
                "sizes": "512x512",
                "type": "image/png",
                "purpose": "any maskable"
            }
        ]
    })
WA_PHONE = "917695887258"
WA_API_KEY = "MFZxwhSxKUa9"
ALERT_PCT = 5.0
ALERT_WATCHLIST = [     "SHALPAINTS", "TATASTEEL", "ETERNAL", "GOLDBEES", "SILVERBEES", "GROWW",
    "MEESHO", "BIKEWO", "CROMPTON", "BANKBARODA", "WIPRO", "SETL", "CUPID",
    "ADANIPOWER", "KITEX", "ANGELONE", "MANAPPURAM", "APOLLO", "DIACABS",
    "BEL", "MAHACOAL", "SURAKSHA", "MARSONS", "URBANCO", "HINDPETRO",
    "SWIGGY", "HAPPSTMNDS", "BPCL", "SHAKTIPUMP", "ITC", "VEDL", "CANBK",
    "SHADOWFAX", "EMUDHRA", "CUB", "HEGAM", "PNB", "RATNAVEER", "GREAVESCOT",
    "SHIPROCKET", "TMPV", "TMCV", "IEX", "VAML", "PINELABS", "SAIL",
    "BLSPOLY", "BIOCON", "HINDCOPPER", "KARURVYSYA", "BHEL", "WELSPUNLIV",
    "JIOFIN", "IOC", "AEQUS", "HUBTOWN", "CMPDI", "SFCTECH", "GAIL",
    "ASHOKLEY", "SAMMAANCAP", "FEDERALBNK", "BLS", "PATANJALI", "EXICOM",
    "TATAPOWER", "NATIONALUM", "HDFCGOLD", "ITCHOTELS", "JSLL", "ONGC",
    "UTLSOLAR", "GOLDIETF", "ZETWERK", "ITI", "FOODLINK", "POWERGRID",
    "PPLPHARMA", "SILVERIETF", "AFCONS", "BSOFT", "NTPC", "GOLD1", "RVNL",
    "MOTHERSON", "EXIDEIND", "BANKINDIA", "PFC", "SHRINGARMS", "PWL",
    "SKMEGGPROD", "STEAMHOUSE", "HDFCSILVER", "ANANTRAJ", "MIDHANI",
    "MOSCHIP", "SAMBHV", "NELCAST", "CMSINFO", "COALINDIA", "VEEGALAND",
    "TRITURBINE", "MOMSBELIEF", "NYKAA", "REFEX", "INDUSTOWER", "LCL",
    "UNIONBANK", "BELRISE", "LICI", "IREDA", "JSWCEMENT", "OIL", "JWL",
    "HFCL", "NDLVENTURE", "MARINE", "RECLTD", "MRPL", "CONCOR", "REDINGTON",
    "VIYASH", "TARIL", "KEC", "ABCAPITAL", "POWERICA", "BANDHANBNK",
    "QUICKHEAL", "ENGINERSIN", "PDSL", "AGIIL", "FIRSTCRY", "JKTYRE", "FSL",
    "ARFIN", "SBIGOLD", "DCBBANK", "CIEINDIA", "LTF", "VBL", "SPARC",
    "RAILTEL", "HINDOILEXP", "KECL", "NEWGEN", "SKYWAYS", "KARAMTARA",
    "AMBUJACEM", "RBLBANK", "TRIVENI", "TIMETECHNO", "SUKHJITS", "BEPL",
    "IRCTC", "VIPIND", "TEJASNET", "SBISILVER", "AVANTEL", "PETRONET",
    "FIVESTAR", "PARAGMILK", "ACMESOLAR", "SILVER", "TRANSRAILL", "KTKBANK",
    "DECNGOLD", "SCI", "J&KBANK", "POONAWALLA", "MILKYMIST", "RHIM", "DABUR",
    "FILATEX", "RBMINFRA", "MANAKCOAT", "ARVIND", "RMC", "MEDIASSIST",
    "V2RETAIL", "LEMONTREE", "AARTIIND", "IOLCP", "AEROPLANE", "APOLLOTYRE",
    "XTRANET", "SHANTIGOLD", "VRLLOG", "BORORENEW", "INDIACEM", "VIKRAMSOLR",
    "SONATSOFTW", "HEROMOTORS", "GLASSWALL", "CESC", "HUDCO", "STALLION",
    "CASTROLIND", "EMMVEE", "GUJENERGY", "TFCILTD", "BGRENERGY", "GMDCLTD",
    "ORIANA", "SUNFLAG", "JSWINFRA", "INDOCO", "JAMNAAUTO", "COMSYN",
    "HALDYNGL", "DELHIVERY", "UTTAMS import base64
import csv
import io
import os
import time
import requests
import struct
import zlib
from flask import Response
import openpyxl
import yfinance as yf
from flask import Flask, render_template, jsonify, request, send_file, Response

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
    "SHALPAINTS", "TATASTEEL", "ETERNAL", "GOLDBEES", "SILVERBEES", "GROWW",
    "MEESHO", "BIKEWO", "CROMPTON", "BANKBARODA", "WIPRO", "SETL", "CUPID",
    "ADANIPOWER", "KITEX", "ANGELONE", "MANAPPURAM", "APOLLO", "DIACABS",
    "BEL", "MAHACOAL", "SURAKSHA", "MARSONS", "URBANCO", "HINDPETRO",
    "SWIGGY", "HAPPSTMNDS", "BPCL", "SHAKTIPUMP", "ITC", "VEDL", "CANBK",
    "SHADOWFAX", "EMUDHRA", "CUB", "HEGAM", "PNB", "RATNAVEER", "GREAVESCOT",
    "SHIPROCKET", "TMPV", "TMCV", "IEX", "VAML", "PINELABS", "SAIL",
    "BLSPOLY", "BIOCON", "HINDCOPPER", "KARURVYSYA", "BHEL", "WELSPUNLIV",
    "JIOFIN", "IOC", "AEQUS", "HUBTOWN", "CMPDI", "SFCTECH", "GAIL",
    "ASHOKLEY", "SAMMAANCAP", "FEDERALBNK", "BLS", "PATANJALI", "EXICOM",
    "TATAPOWER", "NATIONALUM", "HDFCGOLD", "ITCHOTELS", "JSLL", "ONGC",
    "UTLSOLAR", "GOLDIETF", "ZETWERK", "ITI", "FOODLINK", "POWERGRID",
    "PPLPHARMA", "SILVERIETF", "AFCONS", "BSOFT", "NTPC", "GOLD1", "RVNL",
    "MOTHERSON", "EXIDEIND", "BANKINDIA", "PFC", "SHRINGARMS", "PWL",
    "SKMEGGPROD", "STEAMHOUSE", "HDFCSILVER", "ANANTRAJ", "MIDHANI",
    "MOSCHIP", "SAMBHV", "NELCAST", "CMSINFO", "COALINDIA", "VEEGALAND",
    "TRITURBINE", "MOMSBELIEF", "NYKAA", "REFEX", "INDUSTOWER", "LCL",
    "UNIONBANK", "BELRISE", "LICI", "IREDA", "JSWCEMENT", "OIL", "JWL",
    "HFCL", "NDLVENTURE", "MARINE", "RECLTD", "MRPL", "CONCOR", "REDINGTON",
    "VIYASH", "TARIL", "KEC", "ABCAPITAL", "POWERICA", "BANDHANBNK",
    "QUICKHEAL", "ENGINERSIN", "PDSL", "AGIIL", "FIRSTCRY", "JKTYRE", "FSL",
    "ARFIN", "SBIGOLD", "DCBBANK", "CIEINDIA", "LTF", "VBL", "SPARC",
    "RAILTEL", "HINDOILEXP", "KECL", "NEWGEN", "SKYWAYS", "KARAMTARA",
    "AMBUJACEM", "RBLBANK", "TRIVENI", "TIMETECHNO", "SUKHJITS", "BEPL",
    "IRCTC", "VIPIND", "TEJASNET", "SBISILVER", "AVANTEL", "PETRONET",
    "FIVESTAR", "PARAGMILK", "ACMESOLAR", "SILVER", "TRANSRAILL", "KTKBANK",
    "DECNGOLD", "SCI", "J&KBANK", "POONAWALLA", "MILKYMIST", "RHIM", "DABUR",
    "FILATEX", "RBMINFRA", "MANAKCOAT", "ARVIND", "RMC", "MEDIASSIST",
    "V2RETAIL", "LEMONTREE", "AARTIIND", "IOLCP", "AEROPLANE", "APOLLOTYRE",
    "XTRANET", "SHANTIGOLD", "VRLLOG", "BORORENEW", "INDIACEM", "VIKRAMSOLR",
    "SONATSOFTW", "HEROMOTORS", "GLASSWALL", "CESC", "HUDCO", "STALLION",
    "CASTROLIND", "EMMVEE", "GUJENERGY", "TFCILTD", "BGRENERGY", "GMDCLTD",
    "ORIANA", "SUNFLAG", "JSWINFRA", "INDOCO", "JAMNAAUTO", "COMSYN",
    "HALDYNGL", "DELHIVERY", "UTTAMSUGAR", "GAJA", "ARIS", "MARKSANS", "MOIL",
    "GMRAIRPORT", "GENUSPOWER", "PFOCUS", "GPIL", "LEAPIND", "NRBBEARING",
    "MBAPL", "IVALUE", "BERGEPAINT", "PCBL", "ICICILIFE", "BIRET", "JUBLFOOD",
    "MKJEWELS", "MANOMAY", "KRT", "INDIGRID", "TATACAP", "LALITHAA",
    "LXCHEM", "PRAJIND", "INOXGREEN", "RAIN", "GOLDAXIS", "SPORTKING",
    "TENNIND", "APTUS", "DHAMPURSUG", "JBMA", "EMAMILTD", "FINOPB", "MUFIN",
    "TEXRAIL", "EDELWEISS", "THOMASCOOK", "NIACL", "TRUALT", "KPIGREEN",
    "IRCON", "GOCOLORS", "PANAMAPET", "SONA", "KROSS", "EIHAHOTELS",
    "OSWALPUMPS", "SHALBY", "CSBBANK", "TSFINV", "GPPL", "SAKSOFT",
    "EMBASSY", "NAZARA", "RESPONIND", "MINDSPACE", "PARADEEP", "NCC",
    "SILVERAG", "ARMEE", "MOBIKWIK", "IONEXCHANG", "KKJEWELS", "ELECON",
    "PTC", "THOMASCOTT", "DEEPA", "KPEL", "WALCHANNAG", "SWSOLAR", "CGCL",
    "INDIAGLYCO", "JYOTHYLAB", "EIHOTEL", "JLHL", "JINDALSAW", "SYNGENE",
    "PRINCEPIPE", "SANGHVIMOV", "JAGSNPHARM", "VGUARD", "JAYBARMARU", "KRBL",
    "ROLEXRINGS", "HINDWAREAP", "HDFIRE", "SSWL", "JAYKAY", "REDTAPE",
    "LOKESHMACH", "FDC", "RAJPUTANA", "RSL", "JMFINANCIL", "JSFB", "AWL",
    "JKSHAH", "M&MFIN", "GARUDA", "CANHLIFE", "HGSINDIALT", "DBOL",
    "CHEMPLASTS", "HEXT", "ONWARDTEC", "NORTHARC", "JNKINDIA", "ROSSARI",
    "SILVERBETA", "ASHOKA", "NXST", "PATELRMART", "CAMPUS", "SENCO",
    "GOLDETF", "IGL", "ZAGGLE", "AEGISVOPAK", "TECHERA", "PACEDIGITK",
    "QUADFUTURE", "EMIL", "IXIGO", "AJMERA", "CELLO", "TVSSCS", "CRYSTALCP",
    "CHAMBLFERT", "KOPRAN", "DYCL", "MVGJL", "GOLDBETA", "SAMHI", "DIFFNKG",
    "DAMCAPITAL", "GSFC", "MBEL", "KOLTEPATIL", "BLSE", "MAXVOLT", "BAGMANE",
    "PNCINFRA", "DCXINDIA", "ROUTE", "BECTORFOOD", "GENESYS", "KRISHANA",
    "RUNWALENTR", "SWANCORP", "RITES", "KMCSHIL", "SATIN", "RELAXO",
    "SACHEEROME", "CANTABIL", "VARMORA", "BHAGERIA", "UDS", "IRMENERGY",
    "AFFORDABLE", "SUVEN", "NLCINDIA", "RAMKY", "LTFOODS", "FMGOETZE",
    "RALLIS", "GOLDIAM", "RCF", "CRAMC", "BLEL", "SUPREMEPWR", "DEVYANI",
    "JKPAPER", "DENTA", "AWFIS", "EIEL", "USHAMART", "VINCOFE", "APOLLOPIPE",
    "INDRAMEDCO", "FUSION", "TALBROAUTO", "KANSAINER", "TNPETRO", "MENONBE",
    "POCL", "CEIGALL", "SPMLINFRA", "SIRCA", "GANDHAR", "LOTUSDEV",
    "SILVERAXIS", "LASERPOWER", "DCAL", "ESILVER", "ADROITIND", "RITCO",
    "BAJAJELEC", "SWASTIKAIN", "KIRLFER", "KNACK", "ARTEMISMED", "KNAGRI",
    "EPACK", "SUNTECK", "PARKHOSPS", "MAHLOG", "LIKHITHA", "STARCEMENT",
    "ZYDUSWELL", "FUSIONCX", "GNFC", "PRECWIRE", "TGVSL", "ORIENTELEC",
    "ASIANENE", "DLINKINDIA", "FELIX", "TCIEXP", "APEXECO", "CCAVENUE", "ACI",
    "EMSLIMITED", "ASHAPURMIN", "RAJRATAN", "BOROLTD", "ENNATURE", "FEDFINA",
    "VAIBHAVGBL", "GHCLTEXTIL", "JAINREC", "HERITGFOOD", "BHARATWIRE", "GKSL",
    "SULA", "KISSHT", "FINPIPE", "BAJAJCON", "IIFLCAPS", "SURYAROSNI",
    "BFINVEST", "HEMIPROP", "SARDAEN", "REPCOHOME", "BOMDYEING", "HGINFRA",
    "MLKFOOD", "SURYODAY", "CYBERTECH", "BAJAJST", "GICRE", "PENIND",
    "INDOAMIN", "APRAMEYA", "HARSHA", "RIIT", "20MICRONS", "HIKAL",
    "RELIGARE", "HEIDELBERG", "PICCADIL", "GHCL", "TAC", "JMA", "KNRCON",
    "SLONE", "ORIENTCABL", "CSLFINANCE", "VIMTALABS", "ATULAUTO", "JUNIPER",
    "SUMICHEM", "CUBEXTUB", "MAFATIND", "GREENLAM", "GOPAL", "PRAKASH",
    "MAHLIFE", "SHAREINDIA", "GGBL", "EVEREADY", "AURUM", "MODIS",
    "LATENTVIEW", "QUESS", "SHREEPUSHK", "SANDUMA", "CUBEINVIT", "MASFIN",
    "IGARASHI", "INDUSINVIT", "SHANKARA", "RBZJEWEL", "BIRLACABLE",
    "PANACEABIO", "MARKOLINES", "TARC", "NOCIL", "VRAJ", "EPL", "TIPSFILMS",
    "BHAGCHEM", "ELLEN", "ELEVATE", "KSOLVES", "GODIGIT", "NCLIND",
    "MOLDTKPAC", "DOLLAR", "JNPR", "STEELCAS", "BALMLAWRIE", "ALEMBICLTD",
    "APEX", "SAATVIKGL", "INTERARCH", "GULPOLY", "SOLARWORLD", "SHK", "STYL",
    "GPTINFRA", "INFINIUM", "KOTIC", "MOSILVER", "SEKURITIND", "INDOFARM",
    "NAHARSPING", "SHIVALIK", "INDIANHUME", "GREENPANEL", "RUPA", "RSYSTEMS",
    "ECOSMOBLTY", "VESUVIUS", "VSSL", "AADHARHFC", "VLSFINANCE", "AARTIDRUGS",
    "ORIENTHOT", "PRIORITY", "CRIZAC", "BAJAJHCARE", "VSTIND", "NUVOCO",
    "ORBTEXP", "OMPOWER", "ARVINDFASN", "GAEL", "ARCIL", "AMANTA",
    "KIRIINDUS", "MONTECARLO", "KRONOX", "SALZERELEC", "GERMAN", "ALPHAGEO",
    "AWHCL", "RSWM", "ZIMLAB", "INFOBEAN", "STUDDS", "SRM", "BODALCHEM",
    "BLACKROSE", "AVTNPL", "PERNIASPOP", "MUTHOOTMF", "CENTENKA", "MUKANDLTD",
    "RELTD", "BSLGOLDETF", "JSIPL", "ADVENZYMES", "GOKULAGRO", "RIR",
    "WINDMACHIN", "BHARATSE", "RELCHEMQ", "VNL", "ABCIND", "ARKADE", "SRIT",
    "TNPL", "GYFTR", "GREENPLY", "OCCLLTD", "DDEVPLSTIK", "SAPPHIRE", "PML",
    "DTIL", "TARSONS", "AYE", "MBECL", "SANDHAR", "QGOLDHALF", "MINDTECK",
    "SPANDANA", "VINYLINDIA", "OMFREIGHT", "MHRIL", "DBL", "BLUSPRING",
    "IIRM", "ADFFOODS", "SECMARK", "HITECHCORP", "5PAISA", "MANYAVAR",
    "TVSELECT", "ARSSBL", "MAKERSL", "ORIENTTECH", "DPWIRES", "MONARCH",
    "AYMSYNTEX", "CMRGREEN", "CLSEL", "IKIO", "SILINV", "STERTOOLS", "TAJGVK",
    "WAAREEINDO", "JSWDULUX", "MANAKSTEEL", "EPACKPEB", "PARKHOTELS", "HPL",
    "GSPLTRANS", "BONDADA", "TANAA", "VETO", "SILVER360", "AEROENTER",
    "GUJTHEM", "GIPCL", "MPIMANIPAL", "RGL", "HLEGLAS", "NAVNETEDUL",
    "DBCORP", "ASHIANA", "EFCIL", "UNIENTER", "SCHAND", "GEMAROMA", "MMP",
    "HARIOMPIPE", "ASAL", "IPL", "CAPITALSFB", "CHEMCON", "HGS",
    "INNOVISION", "MAHSEAMLES", "ZODIAC", "POEL", "MUTHOOTCAP", "BFUTILITIE",
    "PROSTARM", "BUILDPRO", "FERMENTA", "LAOPALA", "PRABHA", "JARO",
    "LANDMARK", "TEXINFRA", "TVTODAY", "EUREKAFORB", "SHAHINVEST",
    "VALIANTORG", "SHERVANI", "CAPACITE", "ADVANCE", "MHLXMIRU", "JKIPL",
    "JKIL", "LICMFGOLD", "ORIENTCEM", "SURAJEST", "FABTECH", "NAHARINDUS",
    "INDSWFTLAB", "WPIL", "CEWATER", "KHAITANLTD", "DHABRIYA", "WONDERLA",
    "PODDARMENT", "KSE", "INDOBORAX", "SIS", "HUHTAMAKI", "LGHL", "GUFICBIO",
    "GICHSGFIN", "BAJEL", "PURVA", "RAMCOIND", "ITL", "WORTHPERI", "WAKEFIT",
    "SIMPLEXINF", "HINDADH", "JITFINFRA", "SUPRAJIT", "IVZINGOLD",
    "MARATHON", "KIOCL", "GLOBALVECT", "RAMBHAJO", "MOGOLD", "GPTHEALTH",
    "ECORECO", "MEIL", "HERANBA", "ONEGLOBAL", "HINDCOMPOS", "NIITMTS", "SAB",
    "SOUTHWEST", "SHRADDHA", "KLBRENG-B", "EUROPRATIK", "GLOBAL", "ZUARIIND",
    "THAKDEV", "YOGI", "BAJAJINDEF", "AMNPLST", "UNIVASTU", "CGVAK",
    "S&SPOWER", "KHADIM", "SUPERHOUSE", "BRAHMVIRAT", "OMAXAUTO", "KKCL",
    "UNITEDTEA", "ASHIKAG", "IFGLEXPOR", "ASAHISONG", "MAMATA", "PRIMESECU",
    "TERASOFT", "ROHLTD", "NIPPOBATRY", "LAMBODHARA", "FLAIR", "KANPRPLA",
    "JAYAGROGN", "MANINFRA", "ARHAM", "PLATIND", "ALLTIME", "WANBURY",
    "CPEDU", "SEIL", "UEL", "MAXIND", "LORDSCHLO", "GOLDBND", "LCCPROJECT",
    "ORIRAIL", "STANLEY", "TIRUMALCHM", "NACLIND", "BOROSCI", "AAREYDRUGS",
    "ANANTAM", "PRSMJOHNSN", "GODAVARIB", "KCP", "JTEKTINDIA""MATANGI","MAHABANK",
    "SHUKRAMED","C2C","BI","NRL","KALAMANDIR","PRAMODINI","PHANTOMFX","ARABIAN","KARNIKA",
    "SYSTANGO","PRECAM"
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


@app.route("/api/export", methods=["POST"])
def api_export():
    payload = request.get_json(silent=True) or {}
    rows = payload.get("stocks", [])

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "NSE Screener"
    ws.append(["Symbol", "Live Price (INR)", "Value Diff", "Change (%)", "Day High", "Day Low"])

    for item in rows:
        ws.append([
            item.get("symbol", ""),
            item.get("price", ""),
            item.get("change", ""),
            item.get("pct_change", ""),
            item.get("high", ""),
            item.get("low", ""),
        ])

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)

    return send_file(
        buf,
        as_attachment=True,
        download_name="NSE_Live_Screener.xlsx",
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    




def make_png(size):
    # Generates a solid #0f172a dark-slate PNG with a #38bdf8 sky-blue inner square
    bg = b"\x0f\x17\x2a\xff"
    fg = b"\x38\xbd\xf8\xff"
    margin = size // 4
    rows = []
    for y in range(size):
        row = bytearray(b"\x00")
        for x in range(size):
            if margin <= x < size - margin and margin <= y < size - margin:
                row.extend(fg)
            else:
                row.extend(bg)
        rows.append(bytes(row))
    raw = b"".join(rows)

    def chunk(tag, data):
        return struct.pack("!I", len(data)) + tag + data + struct.pack("!I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack("!IIBBBBB", size, size, 8, 6, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")

@app.route("/icon-192.png")
def icon_192():
    return Response(make_png(192), mimetype="image/png")

@app.route("/icon-512.png")
def icon_512():
    return Response(make_png(512), mimetype="image/png")

@app.route("/manifest.json")
def manifest():
    return jsonify({
        "id": "/",
        "name": "NSE Live Watchlist",
        "short_name": "NSE Watchlist",
        "description": "Real-time NSE & BSE stock watchlist and portfolio tracker",
        "start_url": "/",
        "display": "standalone",
        "background_color": "#0f172a",
        "theme_color": "#0f172a",
        "orientation": "portrait",
        "icons": [
            {
                "src": "/icon-192.png",
                "sizes": "192x192",
                "type": "image/png",
                "purpose": "any"
            },
            {
                "src": "/icon-512.png",
                "sizes": "512x512",
                "type": "image/png",
                "purpose": "any maskable"
            }
        ]
    })
WA_PHONE = "917695887258"
WA_API_KEY = "MFZxwhSxKUa9"
ALERT_PCT = 5.0
ALERT_WATCHLIST = [     "SHALPAINTS", "TATASTEEL", "ETERNAL", "GOLDBEES", "SILVERBEES", "GROWW",
    "MEESHO", "BIKEWO", "CROMPTON", "BANKBARODA", "WIPRO", "SETL", "CUPID",
    "ADANIPOWER", "KITEX", "ANGELONE", "MANAPPURAM", "APOLLO", "DIACABS",
    "BEL", "MAHACOAL", "SURAKSHA", "MARSONS", "URBANCO", "HINDPETRO",
    "SWIGGY", "HAPPSTMNDS", "BPCL", "SHAKTIPUMP", "ITC", "VEDL", "CANBK",
    "SHADOWFAX", "EMUDHRA", "CUB", "HEGAM", "PNB", "RATNAVEER", "GREAVESCOT",
    "SHIPROCKET", "TMPV", "TMCV", "IEX", "VAML", "PINELABS", "SAIL",
    "BLSPOLY", "BIOCON", "HINDCOPPER", "KARURVYSYA", "BHEL", "WELSPUNLIV",
    "JIOFIN", "IOC", "AEQUS", "HUBTOWN", "CMPDI", "SFCTECH", "GAIL",
    "ASHOKLEY", "SAMMAANCAP", "FEDERALBNK", "BLS", "PATANJALI", "EXICOM",
    "TATAPOWER", "NATIONALUM", "HDFCGOLD", "ITCHOTELS", "JSLL", "ONGC",
    "UTLSOLAR", "GOLDIETF", "ZETWERK", "ITI", "FOODLINK", "POWERGRID",
    "PPLPHARMA", "SILVERIETF", "AFCONS", "BSOFT", "NTPC", "GOLD1", "RVNL",
    "MOTHERSON", "EXIDEIND", "BANKINDIA", "PFC", "SHRINGARMS", "PWL",
    "SKMEGGPROD", "STEAMHOUSE", "HDFCSILVER", "ANANTRAJ", "MIDHANI",
    "MOSCHIP", "SAMBHV", "NELCAST", "CMSINFO", "COALINDIA", "VEEGALAND",
    "TRITURBINE", "MOMSBELIEF", "NYKAA", "REFEX", "INDUSTOWER", "LCL",
    "UNIONBANK", "BELRISE", "LICI", "IREDA", "JSWCEMENT", "OIL", "JWL",
    "HFCL", "NDLVENTURE", "MARINE", "RECLTD", "MRPL", "CONCOR", "REDINGTON",
    "VIYASH", "TARIL", "KEC", "ABCAPITAL", "POWERICA", "BANDHANBNK",
    "QUICKHEAL", "ENGINERSIN", "PDSL", "AGIIL", "FIRSTCRY", "JKTYRE", "FSL",
    "ARFIN", "SBIGOLD", "DCBBANK", "CIEINDIA", "LTF", "VBL", "SPARC",
    "RAILTEL", "HINDOILEXP", "KECL", "NEWGEN", "SKYWAYS", "KARAMTARA",
    "AMBUJACEM", "RBLBANK", "TRIVENI", "TIMETECHNO", "SUKHJITS", "BEPL",
    "IRCTC", "VIPIND", "TEJASNET", "SBISILVER", "AVANTEL", "PETRONET",
    "FIVESTAR", "PARAGMILK", "ACMESOLAR", "SILVER", "TRANSRAILL", "KTKBANK",
    "DECNGOLD", "SCI", "J&KBANK", "POONAWALLA", "MILKYMIST", "RHIM", "DABUR",
    "FILATEX", "RBMINFRA", "MANAKCOAT", "ARVIND", "RMC", "MEDIASSIST",
    "V2RETAIL", "LEMONTREE", "AARTIIND", "IOLCP", "AEROPLANE", "APOLLOTYRE",
    "XTRANET", "SHANTIGOLD", "VRLLOG", "BORORENEW", "INDIACEM", "VIKRAMSOLR",
    "SONATSOFTW", "HEROMOTORS", "GLASSWALL", "CESC", "HUDCO", "STALLION",
    "CASTROLIND", "EMMVEE", "GUJENERGY", "TFCILTD", "BGRENERGY", "GMDCLTD",
    "ORIANA", "SUNFLAG", "JSWINFRA", "INDOCO", "JAMNAAUTO", "COMSYN",
    "HALDYNGL", "DELHIVERY", "UTTAMSUGAR", "GAJA", "ARIS", "MARKSANS", "MOIL",
    "GMRAIRPORT", "GENUSPOWER", "PFOCUS", "GPIL", "LEAPIND", "NRBBEARING",
    "MBAPL", "IVALUE", "BERGEPAINT", "PCBL", "ICICILIFE", "BIRET", "JUBLFOOD",
    "MKJEWELS", "MANOMAY", "KRT", "INDIGRID", "TATACAP", "LALITHAA",
    "LXCHEM", "PRAJIND", "INOXGREEN", "RAIN", "GOLDAXIS", "SPORTKING",
    "TENNIND", "APTUS", "DHAMPURSUG", "JBMA", "EMAMILTD", "FINOPB", "MUFIN",
    "TEXRAIL", "EDELWEISS", "THOMASCOOK", "NIACL", "TRUALT", "KPIGREEN",
    "IRCON", "GOCOLORS", "PANAMAPET", "SONA", "KROSS", "EIHAHOTELS",
    "OSWALPUMPS", "SHALBY", "CSBBANK", "TSFINV", "GPPL", "SAKSOFT",
    "EMBASSY", "NAZARA", "RESPONIND", "MINDSPACE", "PARADEEP", "NCC",
    "SILVERAG", "ARMEE", "MOBIKWIK", "IONEXCHANG", "KKJEWELS", "ELECON",
    "PTC", "THOMASCOTT", "DEEPA", "KPEL", "WALCHANNAG", "SWSOLAR", "CGCL",
    "INDIAGLYCO", "JYOTHYLAB", "EIHOTEL", "JLHL", "JINDALSAW", "SYNGENE",
    "PRINCEPIPE", "SANGHVIMOV", "JAGSNPHARM", "VGUARD", "JAYBARMARU", "KRBL",
    "ROLEXRINGS", "HINDWAREAP", "HDFIRE", "SSWL", "JAYKAY", "REDTAPE",
    "LOKESHMACH", "FDC", "RAJPUTANA", "RSL", "JMFINANCIL", "JSFB", "AWL",
    "JKSHAH", "M&MFIN", "GARUDA", "CANHLIFE", "HGSINDIALT", "DBOL",
    "CHEMPLASTS", "HEXT", "ONWARDTEC", "NORTHARC", "JNKINDIA", "ROSSARI",
    "SILVERBETA", "ASHOKA", "NXST", "PATELRMART", "CAMPUS", "SENCO",
    "GOLDETF", "IGL", "ZAGGLE", "AEGISVOPAK", "TECHERA", "PACEDIGITK",
    "QUADFUTURE", "EMIL", "IXIGO", "AJMERA", "CELLO", "TVSSCS", "CRYSTALCP",
    "CHAMBLFERT", "KOPRAN", "DYCL", "MVGJL", "GOLDBETA", "SAMHI", "DIFFNKG",
    "DAMCAPITAL", "GSFC", "MBEL", "KOLTEPATIL", "BLSE", "MAXVOLT", "BAGMANE",
    "PNCINFRA", "DCXINDIA", "ROUTE", "BECTORFOOD", "GENESYS", "KRISHANA",
    "RUNWALENTR", "SWANCORP", "RITES", "KMCSHIL", "SATIN", "RELAXO",
    "SACHEEROME", "CANTABIL", "VARMORA", "BHAGERIA", "UDS", "IRMENERGY",
    "AFFORDABLE", "SUVEN", "NLCINDIA", "RAMKY", "LTFOODS", "FMGOETZE",
    "RALLIS", "GOLDIAM", "RCF", "CRAMC", "BLEL", "SUPREMEPWR", "DEVYANI",
    "JKPAPER", "DENTA", "AWFIS", "EIEL", "USHAMART", "VINCOFE", "APOLLOPIPE",
    "INDRAMEDCO", "FUSION", "TALBROAUTO", "KANSAINER", "TNPETRO", "MENONBE",
    "POCL", "CEIGALL", "SPMLINFRA", "SIRCA", "GANDHAR", "LOTUSDEV",
    "SILVERAXIS", "LASERPOWER", "DCAL", "ESILVER", "ADROITIND", "RITCO",
    "BAJAJELEC", "SWASTIKAIN", "KIRLFER", "KNACK", "ARTEMISMED", "KNAGRI",
    "EPACK", "SUNTECK", "PARKHOSPS", "MAHLOG", "LIKHITHA", "STARCEMENT",
    "ZYDUSWELL", "FUSIONCX", "GNFC", "PRECWIRE", "TGVSL", "ORIENTELEC",
    "ASIANENE", "DLINKINDIA", "FELIX", "TCIEXP", "APEXECO", "CCAVENUE", "ACI",
    "EMSLIMITED", "ASHAPURMIN", "RAJRATAN", "BOROLTD", "ENNATURE", "FEDFINA",
    "VAIBHAVGBL", "GHCLTEXTIL", "JAINREC", "HERITGFOOD", "BHARATWIRE", "GKSL",
    "SULA", "KISSHT", "FINPIPE", "BAJAJCON", "IIFLCAPS", "SURYAROSNI",
    "BFINVEST", "HEMIPROP", "SARDAEN", "REPCOHOME", "BOMDYEING", "HGINFRA",
    "MLKFOOD", "SURYODAY", "CYBERTECH", "BAJAJST", "GICRE", "PENIND",
    "INDOAMIN", "APRAMEYA", "HARSHA", "RIIT", "20MICRONS", "HIKAL",
    "RELIGARE", "HEIDELBERG", "PICCADIL", "GHCL", "TAC", "JMA", "KNRCON",
    "SLONE", "ORIENTCABL", "CSLFINANCE", "VIMTALABS", "ATULAUTO", "JUNIPER",
    "SUMICHEM", "CUBEXTUB", "MAFATIND", "GREENLAM", "GOPAL", "PRAKASH",
    "MAHLIFE", "SHAREINDIA", "GGBL", "EVEREADY", "AURUM", "MODIS",
    "LATENTVIEW", "QUESS", "SHREEPUSHK", "SANDUMA", "CUBEINVIT", "MASFIN",
    "IGARASHI", "INDUSINVIT", "SHANKARA", "RBZJEWEL", "BIRLACABLE",
    "PANACEABIO", "MARKOLINES", "TARC", "NOCIL", "VRAJ", "EPL", "TIPSFILMS",
    "BHAGCHEM", "ELLEN", "ELEVATE", "KSOLVES", "GODIGIT", "NCLIND",
    "MOLDTKPAC", "DOLLAR", "JNPR", "STEELCAS", "BALMLAWRIE", "ALEMBICLTD",
    "APEX", "SAATVIKGL", "INTERARCH", "GULPOLY", "SOLARWORLD", "SHK", "STYL",
    "GPTINFRA", "INFINIUM", "KOTIC", "MOSILVER", "SEKURITIND", "INDOFARM",
    "NAHARSPING", "SHIVALIK", "INDIANHUME", "GREENPANEL", "RUPA", "RSYSTEMS",
    "ECOSMOBLTY", "VESUVIUS", "VSSL", "AADHARHFC", "VLSFINANCE", "AARTIDRUGS",
    "ORIENTHOT", "PRIORITY", "CRIZAC", "BAJAJHCARE", "VSTIND", "NUVOCO",
    "ORBTEXP", "OMPOWER", "ARVINDFASN", "GAEL", "ARCIL", "AMANTA",
    "KIRIINDUS", "MONTECARLO", "KRONOX", "SALZERELEC", "GERMAN", "ALPHAGEO",
    "AWHCL", "RSWM", "ZIMLAB", "INFOBEAN", "STUDDS", "SRM", "BODALCHEM",
    "BLACKROSE", "AVTNPL", "PERNIASPOP", "MUTHOOTMF", "CENTENKA", "MUKANDLTD",
    "RELTD", "BSLGOLDETF", "JSIPL", "ADVENZYMES", "GOKULAGRO", "RIR",
    "WINDMACHIN", "BHARATSE", "RELCHEMQ", "VNL", "ABCIND", "ARKADE", "SRIT",
    "TNPL", "GYFTR", "GREENPLY", "OCCLLTD", "DDEVPLSTIK", "SAPPHIRE", "PML",
    "DTIL", "TARSONS", "AYE", "MBECL", "SANDHAR", "QGOLDHALF", "MINDTECK",
    "SPANDANA", "VINYLINDIA", "OMFREIGHT", "MHRIL", "DBL", "BLUSPRING",
    "IIRM", "ADFFOODS", "SECMARK", "HITECHCORP", "5PAISA", "MANYAVAR",
    "TVSELECT", "ARSSBL", "MAKERSL", "ORIENTTECH", "DPWIRES", "MONARCH",
    "AYMSYNTEX", "CMRGREEN", "CLSEL", "IKIO", "SILINV", "STERTOOLS", "TAJGVK",
    "WAAREEINDO", "JSWDULUX", "MANAKSTEEL", "EPACKPEB", "PARKHOTELS", "HPL",
    "GSPLTRANS", "BONDADA", "TANAA", "VETO", "SILVER360", "AEROENTER",
    "GUJTHEM", "GIPCL", "MPIMANIPAL", "RGL", "HLEGLAS", "NAVNETEDUL",
    "DBCORP", "ASHIANA", "EFCIL", "UNIENTER", "SCHAND", "GEMAROMA", "MMP",
    "HARIOMPIPE", "ASAL", "IPL", "CAPITALSFB", "CHEMCON", "HGS",
    "INNOVISION", "MAHSEAMLES", "ZODIAC", "POEL", "MUTHOOTCAP", "BFUTILITIE",
    "PROSTARM", "BUILDPRO", "FERMENTA", "LAOPALA", "PRABHA", "JARO",
    "LANDMARK", "TEXINFRA", "TVTODAY", "EUREKAFORB", "SHAHINVEST",
    "VALIANTORG", "SHERVANI", "CAPACITE", "ADVANCE", "MHLXMIRU", "JKIPL",
    "JKIL", "LICMFGOLD", "ORIENTCEM", "SURAJEST", "FABTECH", "NAHARINDUS",
    "INDSWFTLAB", "WPIL", "CEWATER", "KHAITANLTD", "DHABRIYA", "WONDERLA",
    "PODDARMENT", "KSE", "INDOBORAX", "SIS", "HUHTAMAKI", "LGHL", "GUFICBIO",
    "GICHSGFIN", "BAJEL", "PURVA", "RAMCOIND", "ITL", "WORTHPERI", "WAKEFIT",
    "SIMPLEXINF", "HINDADH", "JITFINFRA", "SUPRAJIT", "IVZINGOLD",
    "MARATHON", "KIOCL", "GLOBALVECT", "RAMBHAJO", "MOGOLD", "GPTHEALTH",
    "ECORECO", "MEIL", "HERANBA", "ONEGLOBAL", "HINDCOMPOS", "NIITMTS", "SAB",
    "SOUTHWEST", "SHRADDHA", "KLBRENG-B", "EUROPRATIK", "GLOBAL", "ZUARIIND",
    "THAKDEV", "YOGI", "BAJAJINDEF", "AMNPLST", "UNIVASTU", "CGVAK",
    "S&SPOWER", "KHADIM", "SUPERHOUSE", "BRAHMVIRAT", "OMAXAUTO", "KKCL",
    "UNITEDTEA", "ASHIKAG", "IFGLEXPOR", "ASAHISONG", "MAMATA", "PRIMESECU",
    "TERASOFT", "ROHLTD", "NIPPOBATRY", "LAMBODHARA", "FLAIR", "KANPRPLA",
    "JAYAGROGN", "MANINFRA", "ARHAM", "PLATIND", "ALLTIME", "WANBURY",
    "CPEDU", "SEIL", "UEL", "MAXIND", "LORDSCHLO", "GOLDBND", "LCCPROJECT",
    "ORIRAIL", "STANLEY", "TIRUMALCHM", "NACLIND", "BOROSCI", "AAREYDRUGS",
    "ANANTAM", "PRSMJOHNSN", "GODAVARIB", "KCP", "JTEKTINDIA""MATANGI","MAHABANK",
    "SHUKRAMED","C2C","BI","NRL","KALAMANDIR","PRAMODINI","PHANTOMFX","ARABIAN","KARNIKA",
    "SYSTANGO","PRECAM"
                  ]

ALERTED_TODAY = {}

def send_whatsapp_alert(message):
    try:
        url = (
            f"http://textmebot.com"
            f"?recipient={WA_PHONE}&apikey={WA_API_KEY}&text={requests.utils.quote(message)}"
        )
        requests.get(url, timeout=8)
        time.sleep(5)
    except Exception as e:
        print("WhatsApp error:", e)

@app.route("/api/test-wa", methods=["GET"])
def api_test_wa():
    send_whatsapp_alert("✅ Test Alert: Python + Vercel + WhatsApp connected!")
    return jsonify({"status": "ok", "message": "Test sent"})

@app.route("/api/check-alerts", methods=["GET"])
def api_check_alerts():
    try:
        today_str = time.strftime("%Y-%m-%d")
        symbols = ALERT_WATCHLIST
        tickers = [f"{s}.NS" for s in symbols]
        triggered = []

        df = yf.download(
            tickers,
            period="5d",
            interval="5m",
            group_by="ticker",
            threads=True,
            progress=False,
        )

        for sym in symbols:
            alert_key = f"{sym}_{today_str}"
            if alert_key in ALERTED_TODAY:
                continue

            ticker = f"{sym}.NS"
            try:
                sub = df[ticker] if len(symbols) > 1 else df
                sub = sub.dropna(subset=["Close"])
                if sub.empty:
                    continue

                if sub.index.tz is None:
                    sub.index = sub.index.tz_localize("UTC").tz_convert("Asia/Kolkata")
                else:
                    sub.index = sub.index.tz_convert("Asia/Kolkata")

                dates = sorted(list(set(sub.index.date)))
                if len(dates) < 2:
                    continue

                latest_day = sub[sub.index.date == dates[-1]]
                prev_day = sub[sub.index.date == dates[-2]]

                price = float(latest_day["Close"].iloc[-1])
                prev = float(prev_day["Close"].iloc[-1])
                pct = round(((price - prev) / prev) * 100, 2) if prev else 0.0

                if abs(pct) >= ALERT_PCT:
                    direction = "UP 📈" if pct > 0 else "DOWN 📉"
                    msg = f"🚨 NSE 5% Alert: {sym} is {direction} {pct}% (Live: ₹{round(price, 2)})"
                    send_whatsapp_alert(msg)
                    ALERTED_TODAY[alert_key] = True
                    triggered.append({"symbol": sym, "pct": pct, "price": round(price, 2)})
            except Exception:
                continue

        return jsonify({"status": "ok", "checked": len(symbols), "alerts_sent": triggered})
    except Exception as err:
        return jsonify({"status": "error", "details": str(err)}), 200

        
        

    
    

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
    
