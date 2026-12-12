# 📈 NSE Live Watchlist & Alert App (`karuppu`)

A lightweight, mobile-friendly Python Flask progressive web application (PWA) deployed on **Vercel** for tracking live stock prices, intraday highs/lows, daily percentage changes, corporate filings, and breaking market news for stocks listed on the **National Stock Exchange (NSE) of India**.

🌐 **Live App:** [https://vercel.app](https://vercel.app)

---

## 🎯 Why This Project Was Built
Retail investors and traders often maintain custom stock watchlists across large Excel spreadsheets (100 to 1,500+ NSE tickers) and need a fast, clutter-free dashboard to check live prices and get instant alerts on mobile or desktop without heavy brokerage terminals.

This project solves three practical challenges:
1. **Bulk Excel-to-Watchlist Tracking:** Automatically scans multi-sheet `.xlsx` / `.xls` files across any column to extract valid NSE symbols without manual entry.
2. **Serverless Speed & Scalability:** Uses `requests.Session` connection pooling, multi-threading (`ThreadPoolExecutor`), in-memory TTL caching (`PRICE_CACHE`), and chunked fetching so large watchlists load smoothly on Vercel without timeouts.
3. **Zero-Database Persistence:** Stores custom watchlists directly in the user's browser via `localStorage` (`nse_custom_syms`) for instant loading and privacy.

---

## ✨ Key Features
- **Live Auto-Refresh:** Automatically updates NSE stock prices (`₹`), Day High, Day Low, Net Change, and Percentage Change with a live countdown.
- **Unlimited Excel Import & Export:** Upload `.xlsx` or `.xls` spreadsheets to import hundreds of NSE symbols at once, or export your filtered table to `NSE_Live_Screener.xlsx`.
- **Interactive Filtering & Sorting:** Instant search bar, one-tap filters (**All**, **▲ Gainers**, **▼ Losers**), and sorting by **Symbol (A–Z)**, **Percentage Change (%)**, or **Price (₹)**.
- **24/7 WhatsApp Alerts:** Sends instant WhatsApp notifications via TextMeBot for price spikes and breaking NSE/BSE corporate events, filings, and market news.
- **PWA Installable:** Generates app icons dynamically so you can install the tracker directly on Android or desktop.
- **Built-in API Diagnostics:** Clean server-side logging accessible anytime via `/api/logs`.

---

## 🛠️ Tech Stack Summary

| Layer | Technology / Library | Purpose in Your Project |
| :--- | :--- | :--- |
| **Frontend UI** | HTML, CSS, JavaScript (`index.html`), `localStorage` | Displays live NSE stock table, filters, search, and auto-refresh countdown. |
| **PWA Support** | `manifest.json` + Python `zlib`/`struct` | Generates dark-slate & sky-blue app icons on the fly so you can install the app on mobile. |
| **Backend API** | Python 3 + Flask (`app.py`) | Routes requests, caches prices (`PRICE_CACHE`), and handles exports and alerts. |
| **Stock Data** | `yfinance` + `requests` + `csv` + `concurrent.futures` | Fetches live NSE equity prices, day high/low, and percentage gainers/losers. |
| **News & Filings** | NSE RSS + Economic Times + Moneycontrol + Livemint + Google News RSS | Pulls real-time stock-specific headlines, corporate events, and exchange filings 24/7. |
| **Excel Import/Export** | `openpyxl` | Parses uploaded `.xlsx`/`.xls` watchlists and generates `NSE_Live_Screener.xlsx`. |
| **WhatsApp Alerts** | TextMeBot REST API | Sends instant WhatsApp messages for price spikes and 24/7 breaking stock news. |
| **Logging** | Python `logging` (`logger_config.py`) | Streams clean application logs to Vercel stdout and exposes the last 100 entries via `/api/logs`. |
| **Hosting** | GitHub + Vercel | Auto-deploys `app.py` to `karuppu-peach.vercel.app` whenever code is pushed to `main`. |

---

## 📁 Project Structure
```text
karuppu/
├── app.py                 # Main Flask backend, NSE price fetcher, Excel handler & /api/logs
├── logger_config.py       # Centralized logging setup (mutes yfinance noise & buffers last 100 logs)
├── nse_alerts.py          # Fetches NSE RSS announcements & Google News RSS updates
├── news_alerts.py         # Fetches Economic Times, Moneycontrol & Livemint market news
├── events_alerts.py       # Fetches corporate events and exchange filings
├── watchlist.py           # Default watchlist symbols and symbol management helpers
├── requirements.txt       # Python dependencies (flask, yfinance, requests, openpyxl)
├── vercel.json            # Vercel Python serverless deployment configuration
├── README.md              # Project documentation
└── templates/
    └── index.html         # Responsive frontend UI & localStorage watchlist manager
```

---

## 🔍 Viewing Logs

1. **Live API Endpoint (JSON):**
   Open [https://vercel.app](https://vercel.app) in your browser to view the last 100 clean application logs (`[app]`, `[nse_alerts]`, `[news_alerts]`, etc.).

2. **Vercel Dashboard:**
   Open your project on [Vercel](https://vercel.com) → **Logs** (or **Deployments** → **Runtime Logs**) to inspect live runtime stdout logs.

### Adding Logging to Any `.py` File
```python
from logger_config import get_logger

logger = get_logger(__name__)

logger.info("Info message")
logger.warning("Warning message")
logger.error("Error message", exc_info=True)
```

---

## 🚀 How to Run Locally

1. **Clone the repository:**
   ```bash
   git clone https://github.com
   cd karuppu
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Start the Flask server:**
   ```bash
   python app.py
   ```

4. **Open in your browser:**
   Visit `http://127.0.0.1:5000`
   
