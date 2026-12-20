from typing import Dict, Any, List
import math


def _safe(value, default=None):
    try:
        if value is None:
            return default
        v = float(value)
        if math.isnan(v) or math.isinf(v):
            return default
        return v
    except (TypeError, ValueError):
        return default


def generate_trading_signal(
    latest: Dict[str, Any],
    structure: Dict[str, Any],
    patterns: List[Dict],
    quality: Dict[str, Any],
    atr_multiplier_sl: float = 1.8,
    rr_targets: List[float] = [1.5, 2.5, 3.5],
    min_confluence: int = 28,
) -> Dict[str, Any]:
    close = _safe(latest.get("analysis_close") or latest.get("Close"))
    atr = _safe(latest.get("ATR_14"))
    adx = _safe(latest.get("ADX_14"), 0)
    plus_di = _safe(latest.get("PLUS_DI"), 0)
    minus_di = _safe(latest.get("MINUS_DI"), 0)
    rsi = _safe(latest.get("RSI_14"))
    macd = _safe(latest.get("MACD"))
    macd_signal = _safe(latest.get("MACD_SIGNAL"))
    macd_hist = _safe(latest.get("MACD_HIST"))
    ema9 = _safe(latest.get("EMA_9"))
    ema21 = _safe(latest.get("EMA_21"))
    ema50 = _safe(latest.get("EMA_50"))
    ema200 = _safe(latest.get("EMA_200"))
    stoch_k = _safe(latest.get("STOCH_K"))
    stoch_d = _safe(latest.get("STOCH_D"))
    vol = _safe(latest.get("Volume"), 0)
    vol_ma = _safe(latest.get("VOLUME_MA20"), 0)

    overall = structure.get("overall", "")
    recent_swing_high = structure.get("recent_swing_high")
    recent_swing_low = structure.get("recent_swing_low")
    swing_high_price = _safe(recent_swing_high.get("price") if recent_swing_high else None)
    swing_low_price = _safe(recent_swing_low.get("price") if recent_swing_low else None)

    bull_score = 0
    bear_score = 0
    reasons = []

    # 1) EMA trend
    if all(v is not None for v in (ema9, ema21, ema50)):
        if ema9 > ema21 > ema50:
            bull_score += 28
            reasons.append("EMA bullish stack 9>21>50")
        elif ema9 < ema21 < ema50:
            bear_score += 28
            reasons.append("EMA bearish stack 9<21<50")
        elif ema9 > ema21:
            bull_score += 10
        elif ema9 < ema21:
            bear_score += 10

    if ema200 is not None and close is not None:
        if close > ema200:
            bull_score += 12
            reasons.append("Price above EMA200")
        else:
            bear_score += 12
            reasons.append("Price below EMA200")

    # 2) ADX + DI
    if adx >= 25:
        if plus_di > minus_di:
            bull_score += 22
            reasons.append(f"Strong +DI (ADX={adx:.1f})")
        elif minus_di > plus_di:
            bear_score += 22
            reasons.append(f"Strong -DI (ADX={adx:.1f})")
    elif adx >= 18:
        if plus_di > minus_di:
            bull_score += 8
        else:
            bear_score += 8

    # 3) MACD
    if macd is not None and macd_signal is not None:
        if macd > macd_signal and (macd_hist or 0) > 0:
            bull_score += 14
            reasons.append("MACD bullish")
        elif macd < macd_signal and (macd_hist or 0) < 0:
            bear_score += 14
            reasons.append("MACD bearish")

    # 4) RSI
    if rsi is not None:
        if rsi >= 55:
            bull_score += 8
        elif rsi <= 45:
            bear_score += 8
        if rsi > 72:
            bear_score += 6
            reasons.append("RSI overbought")
        elif rsi < 28:
            bull_score += 6
            reasons.append("RSI oversold")

    # 5) Stochastic
    if stoch_k is not None and stoch_d is not None:
        if stoch_k > stoch_d and stoch_k < 80:
            bull_score += 6
        elif stoch_k < stoch_d and stoch_k > 20:
            bear_score += 6

    # 6) Structure
    if "Rising" in overall:
        bull_score += 14
        reasons.append("Rising structure")
    elif "Falling" in overall:
        bear_score += 14
        reasons.append("Falling structure")

    # 7) Patterns
    recent_patterns = [p.get("pattern", "") for p in patterns[-5:]]
    bull_patterns = sum(1 for p in recent_patterns if "Bullish" in p or "Hammer" in p)
    bear_patterns = sum(1 for p in recent_patterns if "Bearish" in p or "Shooting Star" in p)
    if bull_patterns > bear_patterns:
        bull_score += 7
        reasons.append(f"Bullish pattern bias ({bull_patterns})")
    elif bear_patterns > bull_patterns:
        bear_score += 7
        reasons.append(f"Bearish pattern bias ({bear_patterns})")

    # 8) Volume
    if vol_ma and vol_ma > 0 and vol > vol_ma * 1.2:
        if bull_score > bear_score:
            bull_score += 6
            reasons.append("Volume above MA20")
        elif bear_score > bull_score:
            bear_score += 6
            reasons.append("Volume above MA20")

    diff = bull_score - bear_score
    if diff >= min_confluence:
        direction = "BUY"
        strength = min(100, 50 + diff)
    elif diff <= -min_confluence:
        direction = "SELL"
        strength = min(100, 50 + abs(diff))
    else:
        direction = "NEUTRAL"
        strength = max(0, 50 - abs(diff))

    # trend_strength: mostly ADX, blended with confluence when directional
    trend_strength = min(100, max(0, int(adx * 2.2)))
    if direction != "NEUTRAL":
        trend_strength = int(trend_strength * 0.65 + strength * 0.35)

    entry = close
    stop_loss = None
    targets = []
    risk_reward = None

    if close is not None and atr is not None and atr > 0 and direction in ("BUY", "SELL"):
        if direction == "BUY":
            if swing_low_price and swing_low_price < close:
                stop_loss = round(min(swing_low_price, close - atr * atr_multiplier_sl), 6)
            else:
                stop_loss = round(close - atr * atr_multiplier_sl, 6)
            risk = entry - stop_loss
            if risk > 0:
                targets = [round(entry + risk * rr, 6) for rr in rr_targets]
                risk_reward = round(rr_targets[0], 2)
        else:
            if swing_high_price and swing_high_price > close:
                stop_loss = round(max(swing_high_price, close + atr * atr_multiplier_sl), 6)
            else:
                stop_loss = round(close + atr * atr_multiplier_sl, 6)
            risk = stop_loss - entry
            if risk > 0:
                targets = [round(entry - risk * rr, 6) for rr in rr_targets]
                risk_reward = round(rr_targets[0], 2)

    quality_score = 70
    status = quality.get("status", "OK")
    if status == "OK":
        quality_score += 15
    elif status == "WARNING":
        quality_score += 5
    else:
        quality_score -= 30
    if quality.get("latest_candle_flat"):
        quality_score -= 15
    if quality.get("latest_volume_zero_or_missing"):
        quality_score -= 10
    valid_indicators = sum(1 for v in [rsi, adx, macd, ema9, ema21, atr] if v is not None)
    quality_score += min(15, valid_indicators * 2)
    if abs(diff) >= 40:
        quality_score += 10
    elif abs(diff) >= 30:
        quality_score += 5
    quality_score = max(0, min(100, quality_score))

    return {
        "direction": direction,
        "entry": round(entry, 6) if entry is not None else None,
        "stop_loss": stop_loss,
        "targets": targets,
        "trend_strength": trend_strength,
        "analysis_quality": quality_score,
        "risk_reward_first_target": risk_reward,
        "bull_score": bull_score,
        "bear_score": bear_score,
        "confluence_diff": diff,
        "reasons": reasons[:8],
        "atr": round(atr, 6) if atr else None,
        "adx": round(adx, 2) if adx is not None else None,
        "note": (
            "سیگنال deterministic پایتون. توصیه معاملاتی نیست. "
            "داده از Toobit Futures (XXX-SWAP-USDT)."
        ),
    }
