<!DOCTYPE html>
<html lang="en">
<head>
    <link rel="manifest" href="/manifest.json" />
  <meta name="theme-color" content="#2563eb" />
  <meta name="apple-mobile-web-app-capable" content="yes" />

  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>NSE Auto Live Price Screener</title>
    
  <style>
    :root {
      --bg: #f8fafc;
      --card: #ffffff;
      --text: #0f172a;
      --muted: #64748b;
      --border: #e2e8f0;
      --primary: #2563eb;
      --green: #16a34a;
      --red: #dc2626;
    }
    * { box-sizing: border-box; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }
    body { margin: 0; background: var(--bg); color: var(--text); padding: 14px; }
    .container { max-width: 960px; margin: 0 auto; background: var(--card); border-radius: 14px; padding: 16px; box-shadow: 0 2px 10px rgba(0,0,0,0.05); }
    h1 { font-size: 20px; margin: 0 0 4px; }
    .sub { font-size: 13px; color: var(--muted); margin-bottom: 14px; }
    .sub span { color: var(--green); font-weight: 600; }
    .controls { display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 12px; }
    input[type="text"], input[type="number"] {
      padding: 8px 10px; border: 1px solid var(--border); border-radius: 8px; font-size: 13px; outline: none;
    }
    input[type="text"] { flex: 1; min-width: 150px; }
    input[type="number"] { width: 95px; }
    button {
      padding: 8px 12px; border: 1px solid var(--border); border-radius: 8px; background: #fff;
      font-size: 13px; font-weight: 600; cursor: pointer; transition: 0.15s;
    }
    button.active { background: #0f172a; color: #fff; border-color: #0f172a; }
    button.primary { background: var(--primary); color: #fff; border-color: var(--primary); }
    button.purple { background: #7c3aed; color: #fff; border-color: #7c3aed; }
    .range-bar { display: flex; flex-wrap: wrap; align-items: center; gap: 6px; margin-bottom: 12px; padding: 10px; background: #f1f5f9; border-radius: 10px; }
    .range-label { font-size: 12px; font-weight: 700; color: #334155; margin-right: 4px; }
    .table-wrap { overflow-x: auto; }
    table { width: 100%; border-collapse: collapse; font-size: 13px; }
    th { text-align: left; padding: 10px 8px; border-bottom: 2px solid var(--border); color: var(--muted); font-size: 11px; text-transform: uppercase; cursor: pointer; }
    td { padding: 10px 8px; border-bottom: 1px solid var(--border); white-space: nowrap; }
    .sym { font-weight: 700; color: #0f172a; }
    .price { font-weight: 700; font-size: 14px; }
    .pos { color: var(--green); font-weight: 600; }
    .neg { color: var(--red); font-weight: 600; }
    .sub-val { display: block; font-size: 11px; color: var(--muted); font-weight: 400; }
    .footer-bar { margin-top: 14px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px; }
  </style>
</head>
<body>
<div class="container">
  <h1>NSE All Stocks Live Screener</h1>
  <div class="sub" id="statusText">Fetching NSE stock list automatically...</div>
  <div class="controls">
    <input type="text" id="searchInput" placeholder="Search symbol (e.g. TATA, BANK)..." oninput="renderTable()" />
    <button class="primary" onclick="refreshLoaded()">Refresh</button>
    <button class="purple" onclick="exportExcel()">Export Excel</button>
    <button id="newsToggleBtn" onclick="toggleNewsPanel()">📰 Open News</button>
  </div>

  <!-- Collapsible News & NSE Announcements Panel -->
  <div id="newsPanel" style="display:none; margin-bottom:12px; padding:12px; background:#f8fafc; border:1px solid #cbd5e1; border-radius:10px;">
    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
      <strong style="font-size:13px; color:#0f172a;">⚡ Live NSE Filings & Market News</strong>
      <div>
        <button onclick="loadNewsPanel(true)" style="padding:4px 8px; font-size:12px;">↻ Reload</button>
        <button onclick="toggleNewsPanel()" style="padding:4px 8px; font-size:12px; color:#dc2626;">✕ Close</button>
      </div>
    </div>
    <div id="newsContent" style="font-size:13px; line-height:1.6; color:#334155;">Click "Open News" to load updates...</div>
  </div>
    

  <!-- Price Range Filter Bar -->
  <div class="range-bar">
    <span class="range-label">Price Range (₹):</span>
    <button id="rng-all" class="active" onclick="setRange(null, null, 'rng-all')">All Prices</button>
    <button id="rng-100-200" onclick="setRange(100, 200, 'rng-100-200')">₹100 – ₹200</button>
    <button id="rng-200-300" onclick="setRange(200, 300, 'rng-200-300')">₹200 – ₹300</button>
    <button id="rng-300-400" onclick="setRange(300, 400, 'rng-300-400')">₹300 – ₹400</button>
    <button id="rng-400-500" onclick="setRange(400, 500, 'rng-400-500')">₹400 – ₹500</button>
    <input type="number" id="minPrice" placeholder="Min ₹" oninput="applyCustomRange()" />
    <input type="number" id="maxPrice" placeholder="Max ₹" oninput="applyCustomRange()" />
  </div>

  <!-- Direction Filter Bar -->
  <div class="controls">
    <button id="dir-all" class="active" onclick="setDir('all')">All (<span id="cnt-all">0</span>)</button>
    <button id="dir-high" onclick="setDir('high')">High (+%)</button>
    <button id="dir-low" onclick="setDir('low')">Low (-%)</button>
  </div>

  <div class="table-wrap">
    <table>
      <thead>
        <tr>
          <th onclick="sortBy('symbol')">Symbol ⇅</th>
          <th onclick="sortBy('price')">Live Price ⇅</th>
          <th onclick="sortBy('pct')">Value Diff ⇅</th>
          <th onclick="sortBy('from_high')">High - Curr ⇅</th>
          <th onclick="sortBy('from_low')">Curr - Low ⇅</th>
        </tr>
      </thead>
      <tbody id="stockBody"></tbody>
    </table>
  </div>
  <div class="footer-bar">
    <span id="matchInfo" class="sub" style="margin:0;">Showing 0 matching stocks</span>
  </div>
</div>

<script>
  let allSymbols = [];
  let loadedCount = 0;
  let stockData = {};
  let minRange = null;
  let maxRange = null;
  let dirFilter = "all";
  let sortCol = "pct";
  let sortAsc = false;
  let isFetching = false;

  async function init() {
    const res = await fetch("/api/symbols");
    allSymbols = await res.json();
    updateStatus();
    await loadAllStocks();
    setInterval(loadAllStocks, 30000);
  }

  function updateStatus() {
    const valid = Object.values(stockData).filter(r => r.price !== "N/A").length;
    document.getElementById("statusText").innerHTML =
      `Loaded <span>${valid}</span> of ${allSymbols.length} NSE stocks • Auto-refresh every 30s`;
  }

    async function init() {
    const res = await fetch("/api/symbols");
    allSymbols = await res.json();
    updateStatus();
    await loadAllStocks();
    setInterval(loadAllStocks, 30000);
  }
  async function loadAllStocks() {
    if (isFetching || allSymbols.length === 0) return;
    isFetching = true;
    await fetchInBatches(allSymbols, 40);
    isFetching = false;
  }
  

  async function refreshLoaded() {
    if (isFetching || loadedCount === 0) return;
    isFetching = true;
    const activeSyms = allSymbols.slice(0, loadedCount);
    await fetchInBatches(activeSyms, 40);
    isFetching = false;
  }

  async function fetchInBatches(symbols, batchSize) {
    for (let i = 0; i < symbols.length; i += batchSize) {
      const batch = symbols.slice(i, i + batchSize);
      try {
        const res = await fetch("/api/prices", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ symbols: batch })
        });
        const rows = await res.json();
        rows.forEach(r => { stockData[r.symbol] = r; });
        updateStatus();
        renderTable();
      } catch (e) {
        console.error("Batch fetch failed:", e);
      }
    }
  }

  const RANGE_BTNS = ["rng-all", "rng-100-200", "rng-200-300", "rng-300-400", "rng-400-500"];

function setRange(min, max, btnId) {
  minRange = min;
  maxRange = max;
  document.getElementById("minPrice").value = min !== null ? min : "";
  document.getElementById("maxPrice").value = max !== null ? max : "";
  RANGE_BTNS.forEach(id => {
    const el = document.getElementById(id);
    if (el) el.classList.toggle("active", id === btnId);
  });
  renderTable();
}

  function applyCustomRange() {
  const minVal = parseFloat(document.getElementById("minPrice").value);
  const maxVal = parseFloat(document.getElementById("maxPrice").value);
  minRange = isNaN(minVal) ? null : minVal;
  maxRange = isNaN(maxVal) ? null : maxVal;
  RANGE_BTNS.forEach(id => {
    const el = document.getElementById(id);
    if (el) el.classList.remove("active");
  });
  renderTable();
  }

  function setDir(dir) {
    dirFilter = dir;
    ["all", "high", "low"].forEach(d => {
      document.getElementById("dir-" + d).classList.toggle("active", d === dir);
    });
    renderTable();
  }

  function sortBy(col) {
    if (sortCol === col) {
      sortAsc = !sortAsc;
    } else {
      sortCol = col;
      sortAsc = col === "symbol";
    }
    renderTable();
  }

  function getFilteredRows() {
    const q = document.getElementById("searchInput").value.trim().toUpperCase();
    return Object.values(stockData).filter(r => {
      if (r.price === "N/A") return false;
      if (q && !r.symbol.includes(q)) return false;
      if (minRange !== null && r.price < minRange) return false;
      if (maxRange !== null && r.price > maxRange) return false;
      if (dirFilter === "high" && r.pct <= 0) return false;
      if (dirFilter === "low" && r.pct >= 0) return false;
      return true;
    }).sort((a, b) => {
      const valA = a[sortCol];
      const valB = b[sortCol];
      if (typeof valA === "string") return sortAsc ? valA.localeCompare(valB) : valB.localeCompare(valA);
      return sortAsc ? valA - valB : valB - valA;
    });
  }

  function renderTable() {
    const rows = getFilteredRows();
    document.getElementById("cnt-all").textContent = rows.length;
    document.getElementById("matchInfo").textContent = `Showing ${rows.length} matching stocks`;

    const tbody = document.getElementById("stockBody");
    tbody.innerHTML = rows.map(r => {
      const cls = r.change >= 0 ? "pos" : "neg";
      const sign = r.change >= 0 ? "+" : "";
      return `
        <tr>
          <td class="sym">${r.symbol}</td>
          <td class="price">${r.price.toFixed(2)}</td>
          <td class="${cls}">${sign}${r.change.toFixed(2)} (${sign}${r.pct.toFixed(2)}%)</td>
          <td>-${r.from_high.toFixed(2)}<span class="sub-val">H: ${r.day_high.toFixed(2)}</span></td>
          <td class="pos">+${r.from_low.toFixed(2)}<span class="sub-val">L: ${r.day_low.toFixed(2)}</span></td>
        </tr>
      `;
    }).join("");
  }

  async function exportExcel() {
  if (!displayedStocks || displayedStocks.length === 0) {
    alert("No stocks to export.");
    return;
  }

  try {
    const res = await fetch("/api/export", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ stocks: displayedStocks })
    });

    if (!res.ok) throw new Error("Export failed");

    const blob = await res.blob();
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "NSE_Live_Screener.xlsx";
    document.body.appendChild(a);
    a.click();
    a.remove();
    window.URL.revokeObjectURL(url);
  } catch (err) {
    alert("Export error: " + err.message);
  }
  }
    

function removeStock(sym) {
    customSyms = customSyms.filter(s => s !== sym);
    localStorage.setItem('nse_custom_syms', JSON.stringify(customSyms));
    if (!hiddenSyms.includes(sym)) {
        hiddenSyms.push(sym);
        localStorage.setItem('nse_hidden_syms', JSON.stringify(hiddenSyms));
    }
    loadedRows = loadedRows.filter(r => r.symbol !== sym);
    rebuildList();
    renderTable();
    updateLiveStatus(true);
}

function resetRemoved() {
    hiddenSyms = [];
    localStorage.removeItem('nse_hidden_syms');
    rebuildList();
    loadBatch(true);
}
  let newsOpen = false;

  function toggleNewsPanel() {
    newsOpen = !newsOpen;
    const panel = document.getElementById("newsPanel");
    const btn = document.getElementById("newsToggleBtn");
    panel.style.display = newsOpen ? "block" : "none";
    btn.textContent = newsOpen ? "✕ Close News" : "📰 Open News";
    btn.classList.toggle("active", newsOpen);
    if (newsOpen) {
      loadNewsPanel();
    }
  }

  async function loadNewsPanel() {
    const box = document.getElementById("newsContent");
    const sym = document.getElementById("searchInput").value.trim().toUpperCase();
    box.innerHTML = "Loading latest NSE filings & news...";
    try {
      const url = sym ? `/api/check-news?symbol=${encodeURIComponent(sym)}&mins=360` : `/api/check-news?mins=360`;
      const res = await fetch(url);
      const data = await res.json();
      if (data.updates && data.updates.length > 0) {
        box.innerHTML = data.updates.map(line => `<div>${line}</div>`).join("");
      } else {
        box.innerHTML = "No new headlines or NSE announcements in the last 6 hours.";
      }
    } catch (e) {
      box.innerHTML = "Failed to load news: " + e.message;
    }
  }
    
init();
</script>
    <script>
  if ("serviceWorker" in navigator) {
    navigator.serviceWorker.register("/sw.js").catch(() => {});
  }
    </script>
    
</body>
</html>
