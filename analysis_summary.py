def _number(value, digits=4):
    try:
        if value is None:
            return None
        number = float(value)
        if number != number:
            return None
        return round(number, digits)
    except (TypeError, ValueError):
        return None


def build_educational_summary(latest):
    close = _number(latest.get("analysis_close"))
    rsi = _number(latest.get("RSI_14"))
    macd = _number(latest.get("MACD"))
    signal = _number(latest.get("MACD_SIGNAL"))
    hist = _number(latest.get("MACD_HIST"))
    adx = _number(latest.get("ADX_14"))
    pdi = _number(latest.get("PLUS_DI"))
    mdi = _number(latest.get("MINUS_DI"))
    k = _number(latest.get("STOCH_K"))
    d = _number(latest.get("STOCH_D"))
    middle = _number(latest.get("BB_MIDDLE"))
    upper = _number(latest.get("BB_UPPER"))
    lower = _number(latest.get("BB_LOWER"))

    result = {
        "close": close,
        "rsi": {"value": rsi, "interpretation": "Not available"}
    }

    if rsi is not None:
        if rsi < 30:
            text = "Below 30: conventionally called oversold; not a prediction."
        elif rsi > 70:
            text = "Above 70: conventionally called overbought; not a prediction."
        else:
            text = "Between 30 and 70: neither conventional threshold is crossed."
        result["rsi"]["interpretation"] = text

    if macd is not None and signal is not None:
        relation = "above" if macd > signal else ("below" if macd < signal else "equal to")
        result["macd"] = {
            "value": macd, "signal": signal, "histogram": hist,
            "interpretation": f"MACD is {relation} its signal line."
        }

    if adx is not None:
        strength = "weak/limited" if adx < 20 else ("moderate" if adx < 25 else "stronger")
        result["adx"] = {
            "value": adx,
            "interpretation": f"ADX reading falls in the {strength} range under common rule-of-thumb bands; ADX does not show direction."
        }

    if pdi is not None and mdi is not None:
        result["directional_indicators"] = {
            "plus_di": pdi, "minus_di": mdi,
            "interpretation": "PLUS_DI is higher." if pdi > mdi else ("MINUS_DI is higher." if mdi > pdi else "PLUS_DI and MINUS_DI are equal.")
        }

    if k is not None or d is not None:
        def stochastic_label(value):
            if value is None:
                return "Unavailable"
            if value < 20:
                return "Below 20"
            if value > 80:
                return "Above 80"
            return "Between 20 and 80"

        result["stochastic"] = {
            "k": k,
            "d": d,
            "k_interpretation": stochastic_label(k),
            "d_interpretation": stochastic_label(d),
            "k_below_20": (k < 20) if k is not None else None,
            "k_above_80": (k > 80) if k is not None else None,
            "d_below_20": (d < 20) if d is not None else None,
            "d_above_80": (d > 80) if d is not None else None,
            "note": "The conventional threshold checks are calculated by Python, not by the language model."
        }

    if all(x is not None for x in (close, lower, middle, upper)):
        if close < lower:
            position = "Below lower band"
        elif close < middle:
            position = "Between lower and middle bands"
        elif close <= upper:
            position = "Between middle and upper bands"
        else:
            position = "Above upper band"
        result["bollinger"] = {
            "close": close, "lower": lower, "middle": middle, "upper": upper,
            "interpretation": position
        }

    ema_values = {}
    for period in (9, 21, 50, 200):
        value = _number(latest.get(f"EMA_{period}"))
        if value is not None:
            ema_values[str(period)] = {
                "value": value,
                "close_above": (close > value) if close is not None else None
            }
    result["ema_comparison"] = ema_values
    result["disclaimer"] = "Educational indicator descriptions only. They are not forecasts or instructions to trade."
    return result
