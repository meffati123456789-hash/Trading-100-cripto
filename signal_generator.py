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
            "score": 0,
            "reasons": ["Missing close or ATR data."],
        }

    reasons = []
    trend_score = 40
    long_votes = 0
    short_votes = 0

    if ema50 is not None and ema200 is not None:
        if close > ema50 and ema50 >= ema200:
            long_votes += 2
            trend_score += 20
            reasons.append("Price above EMA_50 and EMA_50 >= EMA_200.")
        elif close < ema50 and ema50 <= ema200:
            short_votes += 2
            trend_score += 20
            reasons.append("Price below EMA_50 and EMA_50 <= EMA_200.")

    if rsi is not None:
        if rsi < 42:
            long_votes += 1
            trend_score += 10
            reasons.append("RSI_14 below 42 pullback zone.")
        elif rsi > 58:
            short_votes += 1
            trend_score += 10
            reasons.append("RSI_14 above 58 pullback zone.")

    overall = structure.get("overall", "")
    if overall == "Rising swing structure":
        long_votes += 1
        trend_score += 10
        reasons.append("Rising swing structure.")
    elif overall == "Falling swing structure":
        short_votes += 1
        trend_score += 10
        reasons.append("Falling swing structure.")

    recent_names = {p.get("pattern", "") for p in patterns[-5:]}
    has_bull = "Bullish Engulfing candidate" in recent_names or "Hammer candidate" in recent_names
    has_bear = "Bearish Engulfing candidate" in recent_names or "Shooting Star candidate" in recent_names

    if has_bull and not has_bear:
        long_votes += 1
        trend_score += 10
        reasons.append("Recent bullish candle candidate.")
    elif has_bear and not has_bull:
        short_votes += 1
        trend_score += 10
        reasons.append("Recent bearish candle candidate.")

    if adx is not None and adx >= 25:
        trend_score += 10
        reasons.append("ADX_14 >= 25.")
    elif adx is not None and adx >= 20:
        trend_score += 5
        reasons.append("ADX_14 >= 20.")

    quality_score = 100 if quality.get("status") == "OK" else (60 if quality.get("status") == "WARNING" else 0)
    trend_score = int(max(0, min(100, trend_score)))

    if long_votes >= 4 and long_votes > short_votes:
        direction = "LONG"
        sl = close - atr * 1.2
        tp1 = close + atr * 1.0
        tp2 = close + atr * 1.8
    elif short_votes >= 4 and short_votes > long_votes:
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

    score = round((trend_score * 0.7) + (quality_score * 0.3), 1) if direction != "NONE" else 0

    return {
        "direction": direction,
        "entry": round(float(close), 4),
        "stop_loss": round(float(sl), 4) if sl is not None else None,
        "targets": [round(float(tp1), 4), round(float(tp2), 4)] if tp1 is not None else [],
        "trend_strength": trend_score,
        "analysis_quality": int(quality_score),
        "score": score,
        "reasons": reasons,
    }
