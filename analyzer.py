import numpy as np
import pandas as pd


def calculate_indicators(source):
    df = source.copy()
    flat = (
        (df["Open"] == df["High"]) &
        (df["High"] == df["Low"]) &
        (df["Low"] == df["Close"])
    )
    df.loc[flat, ["Open", "High", "Low", "Close"]] = np.nan

    close = df["Close"]
    high = df["High"]
    low = df["Low"]

    for period in (9, 21, 50, 200):
        df[f"EMA_{period}"] = close.ewm(span=period, adjust=False, min_periods=period).mean()

    delta = close.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.ewm(alpha=1/14, adjust=False, min_periods=14).mean()
    avg_loss = loss.ewm(alpha=1/14, adjust=False, min_periods=14).mean()
    rs = avg_gain / avg_loss.replace(0, np.nan)
    df["RSI_14"] = 100 - (100 / (1 + rs))
    df.loc[(avg_loss == 0) & (avg_gain > 0), "RSI_14"] = 100
    df.loc[(avg_gain == 0) & (avg_loss > 0), "RSI_14"] = 0

    ema12 = close.ewm(span=12, adjust=False, min_periods=12).mean()
    ema26 = close.ewm(span=26, adjust=False, min_periods=26).mean()
    df["MACD"] = ema12 - ema26
    df["MACD_SIGNAL"] = df["MACD"].ewm(span=9, adjust=False, min_periods=9).mean()
    df["MACD_HIST"] = df["MACD"] - df["MACD_SIGNAL"]

    previous_close = close.shift(1)
    tr = pd.concat([
        high - low,
        (high - previous_close).abs(),
        (low - previous_close).abs()
    ], axis=1).max(axis=1)
    df["ATR_14"] = tr.ewm(alpha=1/14, adjust=False, min_periods=14).mean()

    up_move = high.diff()
    down_move = -low.diff()
    plus_dm = up_move.where((up_move > down_move) & (up_move > 0), 0.0)
    minus_dm = down_move.where((down_move > up_move) & (down_move > 0), 0.0)
    atr = df["ATR_14"].replace(0, np.nan)
    plus_di = 100 * plus_dm.ewm(alpha=1/14, adjust=False, min_periods=14).mean() / atr
    minus_di = 100 * minus_dm.ewm(alpha=1/14, adjust=False, min_periods=14).mean() / atr
    dx = 100 * (plus_di - minus_di).abs() / (plus_di + minus_di).replace(0, np.nan)
    df["PLUS_DI"] = plus_di
    df["MINUS_DI"] = minus_di
    df["ADX_14"] = dx.ewm(alpha=1/14, adjust=False, min_periods=14).mean()

    middle = close.rolling(20, min_periods=20).mean()
    std = close.rolling(20, min_periods=20).std()
    df["BB_MIDDLE"] = middle
    df["BB_UPPER"] = middle + 2 * std
    df["BB_LOWER"] = middle - 2 * std

    lowest = low.rolling(14, min_periods=14).min()
    highest = high.rolling(14, min_periods=14).max()
    denominator = (highest - lowest).replace(0, np.nan)
    df["STOCH_K"] = 100 * (close - lowest) / denominator
    df["STOCH_D"] = df["STOCH_K"].rolling(3, min_periods=3).mean()

    positive_volume = df["Volume"].where(df["Volume"] > 0)
    df["VOLUME_MA20"] = positive_volume.rolling(20, min_periods=5).mean()
    df["analysis_close"] = close

    usable = df.dropna(subset=["analysis_close"])
    if usable.empty:
        raise RuntimeError("No valid close prices available for analysis.")
    return df, usable.iloc[-1]
