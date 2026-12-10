import os
import sys
import time
import requests
import yfinance as yf
from flask import Flask, jsonify

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from watchlist import ALERT_WATCHLIST


WA_PHONE = "917695887258"
WA_API_KEY = "MFZxwhSxKUa9"
ALERT_PCT = 5.0
ALERTED_TODAY = {}

def send_whatsapp_alert(message):
    try:
        base_url = "http://" + "api." + "textmebot.com" + "/send.php"
        url = f"{base_url}?recipient={WA_PHONE}&apikey={WA_API_KEY}&text={requests.utils.quote(message)}"
        res = requests.get(url, timeout=10)
        time.sleep(6)
        return res.text
    except Exception as e:
        return str(e)
        
        

@app.route("/api/test-wa", methods=["GET"])
def api_test_wa():
    reply = send_whatsapp_alert("✅ Test Alert: Python + Vercel + WhatsApp connected!")
    return jsonify({"status": "ok", "textmebot_reply": reply})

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

        
