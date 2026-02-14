from fastapi import FastAPI, Query
from analyzer import analyze_ticker
import requests
import csv
from datetime import datetime

app = FastAPI()

# ====== ASETUKSET ======
CONFIDENCE_THRESHOLD = 70
TELEGRAM_BOT_TOKEN = "SINUN_TOKEN"
TELEGRAM_CHAT_ID = "SINUN_CHAT_ID"

@app.get("/summary")
def get_summary(ticker: str = Query(..., description="Osakkeen tunnus, esim. AAPL")):
    timeframe = "1h"
    
    # Kutsutaan analyzer.py:n älyä
    analysis = analyze_ticker(ticker, timeframe)

    if not analysis:
        return {"ticker": ticker, "status": "No pattern detected", "confidence": 0}

    # Lasketaan TP ja SL (Teknisesti: 3% TP, 1.5% SL esimerkkinä)
    # Voit muuttaa nämä analyzer.py:stä tulevaksi myöhemmin
    last_price = analysis.get("last_close", 0)
    tp = round(last_price * 1.03, 2)
    sl = round(last_price * 0.985, 2)

    # Rakennetaan viesti
    signal_type = "OSTA 💰" if "Bullish" in analysis["pattern"] or analysis["pattern"] in ["Hammer", "Morning Star", "Three White Soldiers"] else "MYY 🔻"
    
    message = (
        f"{signal_type} – {ticker}\n"
        f"Kuvio: {analysis['pattern']}\n"
        f"Varmuus: {analysis['confidence']}%\n"
        f"Trendi (EMA): {analysis['ema_trend']}\n"
        f"CCI: {round(analysis['cci'], 2)}\n"
        f"-----------\n"
        f"Hinta nyt: {last_price}\n"
        f"Tavoite (TP): {tp}\n"
        f"Stop Loss: {sl}"
    )

    # Palautetaan JSON n8n:lle (n8n hoitaa Telegramin lähetyksen)
    return {
        "ticker": ticker,
        "pattern": analysis["pattern"],
        "confidence": analysis["confidence"],
        "signal_type": signal_type,
        "ema_trend": analysis["ema_trend"],
        "message": message,
        "tp": tp,
        "sl": sl
    }