import yfinance as yf
import pandas as pd
import numpy as np

def analyze_ticker(ticker: str, timeframe: str = "1h"):
    # Ladataan 3kk dataa, jotta indikaattorit (EMA50, RSI) ehtivät vakiantua
    df = yf.download(ticker, interval=timeframe, period="3mo", progress=False)

    if df.empty or len(df) < 100:
        return None

    # Litistetään MultiIndex-sarakkeet (yfinance-korjaus)
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)

    # --- INDIKAATTORIT ---
    df["EMA20"] = df["Close"].ewm(span=20, adjust=False).mean()
    df["EMA50"] = df["Close"].ewm(span=50, adjust=False).mean()
    
    # RSI (14)
    delta = df["Close"].diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
    df["RSI"] = 100 - (100 / (1 + (gain / loss)))
    
    # CCI
    tp = (df["High"] + df["Low"] + df["Close"]) / 3
    df["CCI"] = (tp - tp.rolling(20).mean()) / (0.015 * tp.rolling(20).std())
    
    # MACD
    ema12 = df["Close"].ewm(span=12, adjust=False).mean()
    ema26 = df["Close"].ewm(span=26, adjust=False).mean()
    df["MACD"] = ema12 - ema26
    df["Signal"] = df["MACD"].ewm(span=9, adjust=False).mean()

    # --- DATAN POIMINTA NUMEROINA ---
    # Otetaan kolme viimeisintä kynttilää kuvioita varten
    last = df.iloc[-1]
    p1 = df.iloc[-2]
    p2 = df.iloc[-3]

    o1, c1, h1, l1 = float(p1["Open"]), float(p1["Close"]), float(p1["High"]), float(p1["Low"])
    o2, c2, h2, l2 = float(last["Open"]), float(last["Close"]), float(last["High"]), float(last["Low"])
    o3, c3 = float(p2["Open"]), float(p2["Close"])
    
    body2 = abs(c2 - o2)
    range2 = h2 - l2
    body1 = abs(c1 - o1)

    pattern = None
    confidence = 0

    # --- KYNTTILÄKUVIOIDEN LOGIIKKA ---

    # 1. Engulfing
    if c1 < o1 and c2 > o2 and c2 > o1 and o2 < c1:
        pattern = "Bullish Engulfing"; confidence = 85
    elif c1 > o1 and c2 < o2 and c2 < o1 and o2 > c1:
        pattern = "Bearish Engulfing"; confidence = 85

    # 2. Hammer & Shooting Star
    elif (min(o2, c2) - l2) > body2 * 2 and (h2 - max(o2, c2)) < body2 * 0.5:
        pattern = "Hammer"; confidence = 78
    elif (h2 - max(o2, c2)) > body2 * 2 and (min(o2, c2) - l2) < body2 * 0.5:
        pattern = "Shooting Star"; confidence = 78

    # 3. Morning & Evening Star
    elif c3 < o3 and body1 < abs(c3 - o3) * 0.3 and c2 > o3:
        pattern = "Morning Star"; confidence = 82
    elif c3 > o3 and body1 < abs(c3 - o3) * 0.3 and c2 < o3:
        pattern = "Evening Star"; confidence = 82

    # 4. Marubozu
    elif body2 > range2 * 0.9 and range2 > 0:
        pattern = "Bullish Marubozu" if c2 > o2 else "Bearish Marubozu"; confidence = 75

    # 5. Pin Bar
    elif (h2 - max(o2, c2)) > range2 * 0.6:
        pattern = "Pin Bar (Bearish)"; confidence = 72
    elif (min(o2, c2) - l2) > range2 * 0.6:
        pattern = "Pin Bar (Bullish)"; confidence = 72

    # 6. Inside Bar (Tämä näkyi kuvakaappauksessasi)
    elif h2 < h1 and l2 > l1:
        pattern = "Inside Bar"; confidence = 68

    # 7. Harami
    elif body1 > body2 * 2 and max(o2, c2) < max(o1, c1) and min(o2, c2) > min(o1, c1):
        pattern = "Bullish Harami" if c2 > o2 else "Bearish Harami"; confidence = 70

    # 8. Three White Soldiers / Black Crows
    elif c2 > o2 and c1 > o1 and c3 > o3 and c2 > c1 > c3:
        pattern = "Three White Soldiers"; confidence = 88
    elif c2 < o2 and c1 < o1 and c3 < o3 and c2 < c1 < c3:
        pattern = "Three Black Crows"; confidence = 88

    # 9. Piercing Line & Dark Cloud Cover
    elif c1 < o1 and o2 < l1 and c2 > (o1 + c1) / 2:
        pattern = "Piercing Line"; confidence = 76
    elif c1 > o1 and o2 > h1 and c2 < (o1 + c1) / 2:
        pattern = "Dark Cloud Cover"; confidence = 76

    # 10. Tweezer Bottoms/Tops
    elif abs(l2 - l1) < (range2 * 0.05):
        pattern = "Tweezer Bottom"; confidence = 74
    elif abs(h2 - h1) < (range2 * 0.05):
        pattern = "Tweezer Top"; confidence = 74

    # 11. Doji
    elif body2 <= range2 * 0.1:
        pattern = "Doji"; confidence = 60

    if not pattern:
        return None

    return {
        "pattern": pattern, "confidence": confidence,
        "ema_trend": "up" if float(last["EMA20"]) > float(last["EMA50"]) else "down",
        "cci": float(last["CCI"]), "macd": float(last["MACD"]),
        "macd_signal": float(last["Signal"]), "rsi": float(last["RSI"]),
        "close": float(last["Close"])
    }