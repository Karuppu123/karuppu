# 📈 NSE Live Watchlist

A lightweight, mobile-friendly full-stack web application for tracking real-time stock prices, intraday highs/lows, and daily percentage changes for stocks listed on the **National Stock Exchange (NSE) of India**.

🌐 **Live Demo:** [https://onrender.com](https://onrender.com)

---

## 🎯 Why This Project Was Built
Retail investors and traders often maintain custom stock watchlists across large Excel spreadsheets (100 to 1,500+ NSE tickers) and need a fast, clutter-free dashboard to check live prices on mobile or desktop without heavy brokerage terminals.

This project solves three practical challenges:
1. **Bulk Excel-to-Watchlist Tracking:** Automatically scans multi-sheet `.xlsx` / `.xls` files across any column to extract valid NSE symbols without manual entry.
2. **Cloud-Friendly Speed & Scalability:** Uses `requests.Session` connection pooling, multi-threading (`ThreadPoolExecutor`), in-memory TTL caching, and progressive 150-stock chunked fetching so large watchlists load smoothly on free cloud tiers without timeouts.
3. **Zero-Database Persistence:** Stores custom watchlists directly in the user's browser via `localStorage` for instant loading and privacy.

---

## ✨ Key Features
- **Live Auto-Refresh:** Automatically updates NSE stock prices (`₹`), Day High, Day Low, Net Change, and Percentage Change every 30 seconds.
- **Unlimited Excel Upload:** Upload `.xlsx` or `.xls` spreadsheets to import hundreds of NSE symbols at once.
- **Interactive Filtering & Search:** Instant search bar plus one-tap filters for **All**, **▲ Gainers**, and **▼ Losers**.
- **Multi-Column Sorting:** Sort stocks by **Symbol (A–Z)**, **Percentage Change (%)**, or **Price (₹)**.
- **Watchlist Management:** Add individual tickers, select and bulk-remove stocks, clean invalid `N/A` symbols, or reset to default blue-chip stocks (`RELIANCE`, `TCS`, `INFY`, `HDFCBANK`).
- **Built-in Diagnostics:** Server-side error logging accessible via `/logs`.

---

## 🛠️ Tech Stack
- **Backend:** Python 3, Flask, Gunicorn, `concurrent.futures` (Multi-threading)
- **Data & Parsing:** `requests` (Connection Pooling), Regular Expressions (`re`), `openpyxl` (Excel `.xlsx`/`.xls` parsing)
- **Frontend:** HTML5, CSS3, Vanilla JavaScript (ES6+), Browser `localStorage`
- **Hosting:** Render Cloud

---

## 📁 Project Structure
```text
karuppu/
├── app.py                 # Flask backend, NSE price fetcher, Excel parser & caching
├── requirements.txt       # Python dependencies (flask, requests, openpyxl, gunicorn)
├── README.md              # Project documentation
└── templates/
    └── index.html         # Responsive frontend UI & progressive chunked loader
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

---

## ☁️ Deployment (Render)
- **Build Command:** `pip install -r requirements.txt`
- **Start Command:** `gunicorn --timeout 120 --workers 1 app:app`




# NSE Live Screener & Alert App (`karuppu`)

A Python Flask progressive web application (PWA) deployed on Vercel that tracks live NSE stock prices, corporate filings, and breaking market news, with WhatsApp alerts, Excel export, and a built-in `/api/logs` endpoint.

**Live App:** [https://vercel.app](https://vercel.app)

---

## Tech Stack Summary

| Layer | Technology / Library | Purpose in Your Project |
| :--- | :--- | :--- |
| **Frontend UI** | HTML, CSS, JavaScript (`index.html`) | Displays live NSE stock table, filters, search, and auto-refresh countdown. |
| **PWA Support** | `manifest.json` + Python `zlib`/`struct` | Generates dark-slate & sky-blue app icons on the fly so you can install the app on mobile. |
| **Backend API** | Python + Flask (`app.py`) | Routes requests, caches prices for 20s (`PRICE_CACHE`), and handles exports/alerts. |
| **Stock Data** | `yfinance` + `requests` + `csv` | Fetches live NSE equity prices, day high/low, and percentage gainers/losers. |
| **News & Filings** | NSE RSS + Google News RSS + `xml.etree.ElementTree` | Pulls real-time stock-specific headlines and exchange filings 24/7 without paid news API keys. |
| **Excel Export** | `openpyxl` | Generates and downloads `NSE_Live_Screener.xlsx` directly from your filtered table. |
| **WhatsApp Alerts** | TextMeBot REST API | Sends instant WhatsApp messages for price spikes and 24/7 breaking stock news. |
| **Logging** | Python `logging` (`logger_config.py`) | Streams clean application logs to Vercel stdout and exposes the last 100 entries via `/api/logs`. |
| **Hosting** | GitHub + Vercel | Auto-deploys `app.py` to `karuppu-topaz.vercel.app` whenever you push code to `main`. |


---

## Project Structure

- `app.py` — Main Flask application serving `index.html`, screener APIs, Excel exports, and `/api/logs`.
- `logger_config.py` — Centralized logging setup that silences noisy `yfinance` output and stores the last 100 app logs in memory (`LOG_BUFFER`).
- `nse_updates.py` — Fetches latest NSE corporate announcements and Google News RSS updates.
- `templates/index.html` — Frontend UI for live NSE tracking, filters, and search.

---

## Viewing Logs

1. **API Endpoint (Live JSON):**
   Open [https://vercel.app](https://vercel.app) in your browser to view the last 100 clean application logs (`[app]`, `[nse_updates]`, etc.).

2. **Vercel Dashboard:**
   Open your project on [Vercel](https://vercel.com) → **Logs** (or **Deployments** → **Runtime Logs**) to inspect live runtime logs.

## Adding Logging to Any `.py` File

```python
from logger_config import get_logger

logger = get_logger(__name__)

logger.info("Info message")
logger.warning("Warning message")
logger.error("Error message", exc_info=True)
```

---

## Deploying Updates

```bash
git add README.md
git commit -m "Add README.md with tech stack summary and logging docs"
git push origin main
```


