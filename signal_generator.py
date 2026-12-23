import math


def _is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def generate_trading_signal(latest, structure, patterns, quality):
    latest = latest or {}
    structure = structure or {}
    patterns = patterns or []
    quality = quality or {}

    close = latest.get("analysis_close")
    rsi = latest.get("RSI_14")
    ema50 = latest.get("EMA_50")
    ema200 = latest.get("EMA_200")
    adx = latest.get("ADX_14")
    atr = latest.get("ATR_14")

    if not (_is_num(close) and _is_num(atr)) or atr <= 0:
        return {
            "direction": "NONE",
            "entry": None,
            "stop_loss": None,
            "targets": [],
            "trend_strength": 0,
            "analysis_quality": 0,
            "score": 0,
            "votes": 0,
            "votes_required": 3,
            "reasons": ["Missing or invalid close/ATR data."],
        }

    reasons = []
    trend_score = 40
    long_votes = 0
    short_votes = 0

    if _is_num(ema50) and _is_num(ema200):
        if close > ema50 and ema50 >= ema200:
            long_votes += 2
            trend_score += 20
            reasons.append("Price above EMA_50 and EMA_50 >= EMA_200.")
        elif close < ema50 and ema50 <= ema200:
            short_votes += 2
            trend_score += 20
            reasons.append("Price below EMA_50 and EMA_50 <= EMA_200.")

    if _is_num(rsi):
        if rsi < 50:
            long_votes += 1
            trend_score += 10
            reasons.append("RSI_14 below 50 pullback zone.")
        elif rsi > 50:
            short_votes += 1
            trend_score += 10
            reasons.append("RSI_14 above 50 pullback zone.")

    overall = structure.get("overall", "")
    if overall == "Rising swing structure":
        long_votes += 1
        trend_score += 10
        reasons.append("Rising swing structure.")
    elif overall == "Falling swing structure":
        short_votes += 1
        trend_score += 10
        reasons.append("Falling swing structure.")

    recent_names = {(p or {}).get("pattern", "") for p in patterns[-5:]}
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

    if _is_num(adx):
        if adx >= 25:
            trend_score += 10
            reasons.append("ADX_14 >= 25.")
        elif adx >= 20:
            trend_score += 5
            reasons.append("ADX_14 >= 20.")

    status = quality.get("status")
    quality_score = 100 if status == "OK" else (60 if status == "WARNING" else 0)
    trend_score = int(max(0, min(100, trend_score)))

    votes_required = 3
    if long_votes >= votes_required and long_votes > short_votes:
        direction = "LONG"
        votes_used = long_votes
        sl = close - atr * 1.2
        tp1 = close + atr * 1.0
        tp2 = close + atr * 1.8
        reasons.append(f"Conditions met: {votes_used}/{votes_required} (LONG).")
    elif short_votes >= votes_required and short_votes > long_votes:
        direction = "SHORT"
        votes_used = short_votes
        sl = close + atr * 1.2
        tp1 = close - atr * 1.0
        tp2 = close - atr * 1.8
        reasons.append(f"Conditions met: {votes_used}/{votes_required} (SHORT).")
    else:
        direction = "NONE"
        votes_used = max(long_votes, short_votes)
        sl = None
        tp1 = None
        tp2 = None
        reasons.append(
            f"Insufficient confluence: {votes_used}/{votes_required} (L={long_votes}, S={short_votes}, T={trend_score})."
        )

    score = round((trend_score * 0.7) + (quality_score * 0.3), 1) if direction != "NONE" else 0

    return {
        "direction": direction,
        "entry": round(float(close), 4),
        "stop_loss": round(float(sl), 4) if sl is not None else None,
        "targets": [round(float(tp1), 4), round(float(tp2), 4)] if tp1 is not None else [],
        "trend_strength": trend_score,
        "analysis_quality": int(quality_score),
        "score": score,
        "votes": votes_used,
        "votes_required": votes_required,
        "reasons": reasons,
    }
    
