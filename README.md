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
- 
