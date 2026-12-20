def check_data_quality(df):
    issues = []
    missing = int(df[["Open", "High", "Low", "Close"]].isna().sum().sum())
    duplicates = int(df["timestamp"].duplicated().sum())
    invalid_ohlc = int((
        (df["High"] < df[["Open", "Close", "Low"]].max(axis=1)) |
        (df["Low"] > df[["Open", "Close", "High"]].min(axis=1)) |
        (df[["Open", "High", "Low", "Close"]] <= 0).any(axis=1)
    ).sum())
    flat = int(((df["Open"] == df["High"]) &
                (df["High"] == df["Low"]) &
                (df["Low"] == df["Close"])).sum())
    zero_volume = int((df["Volume"] <= 0).sum())
    negative_volume = int((df["Volume"] < 0).sum())

    if missing:
        issues.append(f"{missing} missing OHLC values")
    if duplicates:
        issues.append(f"{duplicates} duplicate timestamps")
    if invalid_ohlc:
        issues.append(f"{invalid_ohlc} invalid OHLC rows")
    if flat:
        issues.append(f"{flat} flat candles")
    if zero_volume:
        issues.append(f"{zero_volume} zero-volume rows")
    if negative_volume:
        issues.append(f"{negative_volume} negative-volume rows")

    fatal = missing > 0 or duplicates > 0 or invalid_ohlc > 0 or negative_volume > 0
    status = "ERROR" if fatal else ("WARNING" if issues else "OK")

    latest = df.iloc[-1]
    latest_flat = bool(
        latest["Open"] == latest["High"] ==
        latest["Low"] == latest["Close"]
    )
    latest_zero_volume = bool(latest["Volume"] <= 0)

    return {
        "status": status,
        "rows": int(len(df)),
        "missing_ohlc": missing,
        "duplicates": duplicates,
        "invalid_ohlc": invalid_ohlc,
        "flat_candles": flat,
        "zero_volume_rows": zero_volume,
        "latest_candle_flat": latest_flat,
        "latest_volume_zero_or_missing": latest_zero_volume,
        "issues": issues,
    }
