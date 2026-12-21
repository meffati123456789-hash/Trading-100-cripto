def generate_trading_signal(latest, structure, patterns, quality):
    close = latest.get("analysis_close")
    rsi = latest.get("RSI_14")
    ema50 = latest.get("EMA_50")
    ema200 = latest.get("EMA_200")
    adx = latest.get("ADX_14")
    atr = latest.get("ATR_14")

    if close is None or atr is None or atr <= 0:
        return {
            "direction": "NONE",
            "entry": None,
            "stop_loss": None,
            "targets": [],
            "trend_strength": 0,
            "analysis_quality": 0,
            "reasons": ["Missing close or ATR data."],
        }

    reasons = []
    trend_score = 50
    long_votes = 0
    short_votes = 0

    if ema50 is not None and ema200 is not None:
        if close > ema50 and ema50 >= ema200:
            long_votes += 2
            trend_score += 15
            reasons.append("Price above EMA_50 and EMA_50 >= EMA_200.")
        elif close < ema50 and ema50 <= ema200:
            short_votes += 2
            trend_score += 15
            reasons.append("Price below EMA_50 and EMA_50 <= EMA_200.")

    if rsi is not None:
        if rsi < 42:
            long_votes += 1
            reasons.append("RSI_14 below 42 pullback zone.")
        elif rsi > 58:
            short_votes += 1
            reasons.append("RSI_14 above 58 pullback zone.")

    overall = structure.get("overall", "")
    if overall == "Rising swing structure":
        long_votes += 1
        reasons.append("Rising swing structure.")
    elif overall == "Falling swing structure":
        short_votes += 1
        reasons.append("Falling swing structure.")

    recent_names = {p.get("pattern", "") for p in patterns[-5:]}
    if "Bullish Engulfing candidate" in recent_names or "Hammer candidate" in recent_names:
        long_votes += 1
        reasons.append("Recent bullish candle candidate.")
    if "Bearish Engulfing candidate" in recent_names or "Shooting Star candidate" in recent_names:
        short_votes += 1
        reasons.append("Recent bearish candle candidate.")

    if adx is not None and adx >= 20:
        trend_score += 10
        reasons.append("ADX_14 >= 20.")

    quality_score = 100 if quality.get("status") == "OK" else (60 if quality.get("status") == "WARNING" else 0)

    if long_votes >= 3 and long_votes > short_votes:
        direction = "LONG"
        sl = close - atr * 1.2
        tp1 = close + atr * 1.0
        tp2 = close + atr * 1.8
    elif short_votes >= 3 and short_votes > long_votes:
        direction = "SHORT"
        sl = close + atr * 1.2
        tp1 = close - atr * 1.0
        tp2 = close - atr * 1.8
    else:
        direction = "NONE"
        sl = None
        tp1 = None
        tp2 = None
        reasons.append("Insufficient confluence for signal.")

    return {
        "direction": direction,
        "entry": round(float(close), 4),
        "stop_loss": round(float(sl), 4) if sl is not None else None,
        "targets": [round(float(tp1), 4), round(float(tp2), 4)] if tp1 is not None else [],
        "trend_strength": int(max(0, min(100, trend_score))),
        "analysis_quality": int(quality_score),
        "reasons": reasons,
    }
