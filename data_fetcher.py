# data_fetcher.py
import time
import requests
import pandas as pd

BASE_URL = "https://api.toobit.com"

# Toobit futures symbols (restricted to coupon-supported pairs)
SYMBOLS = [
    "BTC-SWAP-USDT",
    "ETH-SWAP-USDT",
    "SOL-SWAP-USDT",
    "DOGE-SWAP-USDT",
    "XRP-SWAP-USDT",
    "GRAM-SWAP-USDT",
    "ADA-SWAP-USDT",
    "SUI-SWAP-USDT",
    "1000SHIB-SWAP-USDT",
    "LTC-SWAP-USDT",
]


def fetch_klines(symbol: str, interval: str = "15m", limit: int = 300) -> pd.DataFrame:
    url = f"{BASE_URL}/quote/v1/klines"
    params = {"symbol": symbol, "interval": interval, "limit": limit}
    headers = {"User-Agent": "Mozilla/5.0"}
    response = requests.get(url, params=params, headers=headers, timeout=25)
    response.raise_for_status()
    data = response.json()

    if isinstance(data, dict):
        rows = data.get("data") or data.get("result") or []
    else:
        rows = data

    if not rows:
        raise RuntimeError(f"No kline data for {symbol}")

    records = []
    for row in rows:
        if not isinstance(row, (list, tuple)) or len(row) < 6:
            continue
        records.append({
            "timestamp": pd.to_datetime(int(row[0]), unit="ms", utc=True),
            "Open": float(row[1]),
            "High": float(row[2]),
            "Low": float(row[3]),
            "Close": float(row[4]),
            "Volume": float(row[5]) if row[5] is not None else 0.0,
        })

    df = pd.DataFrame(records)
    if df.empty:
        raise RuntimeError(f"Empty dataframe for {symbol}")

    df = df.dropna(subset=["Open", "High", "Low", "Close"])
    df = df.drop_duplicates(subset=["timestamp"], keep="last")
    df = df.sort_values("timestamp").reset_index(drop=True)

    valid = (
        (df["Open"] > 0) & (df["High"] > 0) &
        (df["Low"] > 0) & (df["Close"] > 0) &
        (df["High"] >= df[["Open", "Close", "Low"]].max(axis=1)) &
        (df["Low"] <= df[["Open", "Close", "High"]].min(axis=1))
    )
    df = df.loc[valid].reset_index(drop=True)

    if len(df) < 50:
        raise RuntimeError(f"Not enough candles for {symbol}: {len(df)}")

    return df


def fetch_all_symbols(interval: str = "15m", limit: int = 300, sleep_sec: float = 0.12):
    results = {}
    errors = {}
    for symbol in SYMBOLS:
        try:
            results[symbol] = fetch_klines(symbol, interval=interval, limit=limit)
        except Exception as e:
            errors[symbol] = f"{type(e).__name__}: {e}"
        if sleep_sec > 0:
            time.sleep(sleep_sec)
    return results, errors


def fetch_market_data(symbol="BTC-SWAP-USDT", interval="15m", period="3mo", limit=300):
    toobit_symbol = symbol
    if symbol == "GC=F":
        toobit_symbol = "BTC-SWAP-USDT"
    elif "-" not in symbol:
        toobit_symbol = f"{symbol}-SWAP-USDT"

    interval_map = {
        "1h": "1h",
        "15m": "15m",
        "5m": "5m",
        "1m": "1m",
        "4h": "4h",
        "1d": "1d",
    }
    mapped_interval = interval_map.get(interval, interval)
    safe_limit = min(int(limit), 500)

    df = fetch_klines(symbol=toobit_symbol, interval=mapped_interval, limit=safe_limit)
    if len(df) < 30:
        raise RuntimeError(f"Not enough valid candles for {toobit_symbol}: {len(df)}")
    return df
    
