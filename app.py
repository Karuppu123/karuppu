<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>NSE All Stocks Live Price</title>
    <style>
        body { font-family: system-ui, sans-serif; background: #f1f5f9; color: #0f172a; margin: 0; padding: 12px; }
        .box { max-width: 680px; margin: 0 auto; background: #fff; border-radius: 12px; padding: 14px; box-shadow: 0 2px 8px rgba(0,0,0,0.06); }
        h2 { margin: 0 0 4px; font-size: 20px; }
        #msg { margin: 0 0 12px; font-size: 12px; color: #64748b; }
        .row { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 10px; }
        input { flex: 1; min-width: 120px; padding: 8px 10px; border: 1px solid #cbd5e1; border-radius: 8px; font-size: 14px; }
        button { padding: 7px 11px; border: 1px solid #cbd5e1; border-radius: 8px; background: #fff; color: #334155; font-size: 12px; font-weight: 600; cursor: pointer; }
        .primary { background: #2563eb; color: #fff; border-color: #2563eb; }
        .add-btn { background: #059669; color: #fff; border-color: #059669; }
        .xl-btn { background: #0284c7; color: #fff; border-color: #0284c7; }
        .active { background: #0f172a; color: #fff; border-color: #0f172a; }
        .del-btn { border: none; background: #fee2e2; color: #dc2626; font-weight: 700; padding: 4px 8px; border-radius: 6px; font-size: 12px; }
        .tbl-wrap { overflow-x: auto; }
        table { width: 100%; border-collapse: collapse; font-size: 14px; white-space: nowrap; }
        th, td { padding: 10px 6px; border-bottom: 1px solid #e2e8f0; text-align: right; }
        th:first-child, td:first-child { text-align: left; }
        th:last-child, td:last-child { text-align: center; }
        th { font-size: 11px; color: #64748b; text-transform: uppercase; }
        .up { color: #059669; font-weight: 600; }
        .dn { color: #dc2626; font-weight: 600; }
        .sub { display: block; font-size: 11px; color: #64748b; font-weight: 400; }
        .more { width: 100%; margin-top: 12px; background: #f8fafc; font-size: 13px; }
    </style>
</head>
<body>
<div class="box">
    <h2>NSE All Stocks (<span id="cnt">0</span>)</h2>
    <p id="msg">Loading NSE stock list...</p>

    <div class="row">
        <input id="addIn" type="text" placeholder="Add symbol e.g. TATAMOTORS" onkeydown="if(event.key==='Enter')addSymbol()">
        <button class="add-btn" onclick="addSymbol()">+ Add</button>
        <input id="xlIn" type="file" accept=".xlsx,.xls" style="display:none" onchange="uploadExcel()">
        <button class="xl-btn" onclick="document.getElementById('xlIn').click()">Upload Excel</button>
    </div>

    <div class="row">
        <input id="q" type="text" placeholder="Search symbol..." oninput="onSearch()">
        <button class="primary" onclick="loadBatch(true)">Refresh</button>
        <button onclick="resetRemoved()">Reset List</button>
    </div>

    <div class="row">
        <button id="tab-all" class="active" onclick="setMode('all')">All</button>
        <button id="tab-high" onclick="setMode('high')">High (+ Diff)</button>
        <button id="tab-low" onclick="setMode('low')">Low (- Diff)</button>
        <button id="sort-btn" onclick="cycleSort()">Sort: Default</button>
    </div>

    <div class="tbl-wrap">
        <table>
            <thead>
                <tr>
                    <th>Symbol</th>
                    <th>Live Price</th>
                    <th>Value Diff</th>
                    <th>High - Curr</th>
                    <th>Curr - Low</th>
                    <th>Remove</th>
                </tr>
            </thead>
            <tbody id="tb"></tbody>
        </table>
    </div>
    <button id="moreBtn" class="more" style="display:none" onclick="loadBatch(false)">Load Next 50 Stocks</button>
</div>
<script>
let serverSyms = [], allSyms = [], filtered = [], shownCount = 0, loadedRows = [], timer = null;
let mode = 'all', sortMode = 'none';
let customSyms = JSON.parse(localStorage.getItem('nse_custom_syms') || '[]');
let hiddenSyms = JSON.parse(localStorage.getItem('nse_hidden_syms') || '[]');

async function init() {
    const res = await fetch('/api/symbols');
    serverSyms = await res.json();
    rebuildList();
    loadBatch(true);
}

function rebuildList() {
    const hiddenSet = new Set(hiddenSyms);
    allSyms = Array.from(new Set([...customSyms, ...serverSyms])).filter(s => !hiddenSet.has(s));
    document.getElementById('cnt').innerText = allSyms.length;
    const term = document.getElementById('q').value.trim().toUpperCase();
    filtered = term ? allSyms.filter(s => s.includes(term)) : [...allSyms];
}

function addSymbol() {
    const inp = document.getElementById('addIn');
    const sym = inp.value.trim().toUpperCase().replace('.NS', '');
    if (!sym) return;
    hiddenSyms = hiddenSyms.filter(s => s !== sym);
    localStorage.setItem('nse_hidden_syms', JSON.stringify(hiddenSyms));
    customSyms = [sym, ...customSyms.filter(s => s !== sym)];
    localStorage.setItem('nse_custom_syms', JSON.stringify(customSyms));
    document.getElementById('q').value = '';
    inp.value = '';
    rebuildList();
    loadBatch(true);
}

async function uploadExcel() {
    const inp = document.getElementById('xlIn');
    if (!inp.files.length) return;
    const fd = new FormData();
    fd.append('file', inp.files[0]);
    document.getElementById('msg').innerText = 'Reading Excel file...';
    try {
        const res = await fetch('/api/parse-excel', { method: 'POST', body: fd });
        const out = await res.json();
        if (out.symbols && out.symbols.length) {
            hiddenSyms = hiddenSyms.filter(s => !out.symbols.includes(s));
            localStorage.setItem('nse_hidden_syms', JSON.stringify(hiddenSyms));
            customSyms = Array.from(new Set([...out.symbols, ...customSyms]));
            localStorage.setItem('nse_custom_syms', JSON.stringify(customSyms));
            document.getElementById('q').value = '';
            rebuildList();
            loadBatch(true);
        } else {
            document.getElementById('msg').innerText = 'No valid NSE symbols found in Excel.';
        }
    } catch (e) {
        document.getElementById('msg').innerText = 'Excel error: ' + e.message;
    }
    inp.value = '';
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
    render();
}

function resetRemoved() {
    hiddenSyms = [];
    localStorage.removeItem('nse_hidden_syms');
    rebuildList();
    loadBatch(true);
}

function setMode(m) {
    mode = m;
    ['all', 'high', 'low'].forEach(k => {
        document.getElementById('tab-' + k).className = (k === m) ? 'active' : '';
    });
    if (m === 'high') sortMode = 'chg_desc';
    if (m === 'low') sortMode = 'chg_asc';
    updateSortLabel();
    render();
}

function cycleSort() {
    const order = ['none', 'chg_desc', 'chg_asc', 'high_desc', 'low_desc'];
    sortMode = order[(order.indexOf(sortMode) + 1) % order.length];
    updateSortLabel();
    render();
}

function updateSortLabel() {
    const labels = {
        none: 'Sort: Default',
        chg_desc: 'Sort: Value Diff High',
        chg_asc: 'Sort: Value Diff Low',
        high_desc: 'Sort: High - Curr',
        low_desc: 'Sort: Curr - Low'
    };
    document.getElementById('sort-btn').innerText = labels[sortMode];
}

function onSearch() {
    clearTimeout(timer);
    timer = setTimeout(() => {
        rebuildList();
        loadBatch(true);
    }, 250);
}

async function loadBatch(reset) {
    const msg = document.getElementById('msg');
    if (reset) { shownCount = 0; loadedRows = []; }
    const nextBatch = filtered.slice(shownCount, shownCount + 50);
    if (!nextBatch.length) { render(); msg.innerText = 'No matching stocks.'; return; }

    msg.innerText = 'Fetching prices (' + (shownCount + 1) + ' to ' + (shownCount + nextBatch.length) + ' of ' + filtered.length + ')...';
    try {
        const res = await fetch('/api/prices', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ symbols: nextBatch })
        });
        const rows = await res.json();
        loadedRows = loadedRows.concat(rows);
        shownCount += nextBatch.length;
        render();
        document.getElementById('moreBtn').style.display = shownCount < filtered.length ? 'block' : 'none';
        msg.innerText = 'Loaded ' + shownCount + ' of ' + filtered.length + ' stocks - ' + new Date().toLocaleTimeString();
    } catch (e) {
        msg.innerText = 'Error: ' + e.message;
    }
}

function render() {
    let rows = [...loadedRows];
    if (mode === 'high') rows = rows.filter(r => r.price !== 'N/A' && r.change > 0);
    if (mode === 'low') rows = rows.filter(r => r.price !== 'N/A' && r.change < 0);

    if (sortMode === 'chg_desc') {
        rows.sort((a, b) => (b.price === 'N/A' ? -999999 : b.change) - (a.price === 'N/A' ? -999999 : a.change));
    } else if (sortMode === 'chg_asc') {
        rows.sort((a, b) => (a.price === 'N/A' ? 999999 : a.change) - (b.price === 'N/A' ? 999999 : b.change));
    } else if (sortMode === 'high_desc') {
        rows.sort((a, b) => (b.price === 'N/A' ? -999999 : b.from_high) - (a.price === 'N/A' ? -999999 : a.from_high));
    } else if (sortMode === 'low_desc') {
        rows.sort((a, b) => (b.price === 'N/A' ? -999999 : b.from_low) - (a.price === 'N/A' ? -999999 : a.from_low));
    }

    document.getElementById('tb').innerHTML = rows.length ? rows.map(r => {
        const delCell = '<td><button class="del-btn" onclick="removeStock(\'' + r.symbol + '\')">X</button></td>';
        if (r.price === 'N/A') {

    
