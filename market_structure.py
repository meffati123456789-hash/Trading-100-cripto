def find_swing_points(df, window=3):
    highs, lows = [], []
    for i in range(window, len(df) - window):
        high = float(df["High"].iloc[i])
        low = float(df["Low"].iloc[i])
        if high >= float(df["High"].iloc[i-window:i+window+1].max()):
            highs.append({"index": i, "time": str(df["timestamp"].iloc[i]), "price": high})
        if low <= float(df["Low"].iloc[i-window:i+window+1].min()):
            lows.append({"index": i, "time": str(df["timestamp"].iloc[i]), "price": low})
    return highs, lows


def detect_market_structure(df, window=3):
    highs, lows = find_swing_points(df, window)
    high_trend = "Insufficient confirmed swing highs"
    low_trend = "Insufficient confirmed swing lows"

    if len(highs) >= 3:
        a, b, c = [x["price"] for x in highs[-3:]]
        high_trend = "Higher highs" if a < b < c else ("Lower highs" if a > b > c else "Mixed swing highs")
    if len(lows) >= 3:
        a, b, c = [x["price"] for x in lows[-3:]]
        low_trend = "Higher lows" if a < b < c else ("Lower lows" if a > b > c else "Mixed swing lows")

    if high_trend == "Higher highs" and low_trend == "Higher lows":
        overall = "Rising swing structure"
    elif high_trend == "Lower highs" and low_trend == "Lower lows":
        overall = "Falling swing structure"
    else:
        overall = "Mixed or transitioning structure"

    return {
        "overall": overall,
        "highs_description": high_trend,
        "lows_description": low_trend,
        "recent_swing_high": highs[-1] if highs else None,
        "recent_swing_low": lows[-1] if lows else None,
        "note": "Swing points are confirmed only after the selected right-side window; the newest candles are not treated as confirmed pivots."
    }
