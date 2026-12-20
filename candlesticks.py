def detect_candlestick_patterns(df, lookback=30):
    data = df.tail(lookback).reset_index(drop=True)
    found = []

    for i in range(len(data)):
        row = data.iloc[i]
        o, h, l, c = [float(row[x]) for x in ("Open", "High", "Low", "Close")]
        body = abs(c - o)
        candle_range = h - l
        if candle_range <= 0:
            continue

        upper = h - max(o, c)
        lower = min(o, c) - l
        name = None

        if body / candle_range <= 0.10:
            name = "Doji candidate"
        elif lower >= body * 2 and upper <= body and c >= o:
            name = "Hammer candidate"
        elif upper >= body * 2 and lower <= body and c <= o:
            name = "Shooting Star candidate"

        if i > 0:
            prev = data.iloc[i - 1]
            po, pc = float(prev["Open"]), float(prev["Close"])
            if c > o and pc < po and o <= pc and c >= po:
                name = "Bullish Engulfing candidate"
            elif c < o and pc > po and o >= pc and c <= po:
                name = "Bearish Engulfing candidate"

        if name:
            found.append({
                "time": str(row["timestamp"]),
                "pattern": name,
                "close": c,
            })

    return found
