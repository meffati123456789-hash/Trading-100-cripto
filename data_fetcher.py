# data_fetcher.py
import time
import requests
import pandas as pd

BASE_URL = "https://api.toobit.com"

# 100 futures symbols (Toobit format). Edit as needed.
SYMBOLS = [
    "BTC-SWAP-USDT", "ETH-SWAP-USDT", "BNB-SWAP-USDT", "SOL-SWAP-USDT", "XRP-SWAP-USDT",
    "DOGE-SWAP-USDT", "ADA-SWAP-USDT", "AVAX-SWAP-USDT", "DOT-SWAP-USDT", "LINK-SWAP-USDT",
    "MATIC-SWAP-USDT", "LTC-SWAP-USDT", "UNI-SWAP-USDT", "ATOM-SWAP-USDT", "ETC-SWAP-USDT",
    "FIL-SWAP-USDT", "APT-SWAP-USDT", "ARB-SWAP-USDT", "OP-SWAP-USDT", "NEAR-SWAP-USDT",
    "INJ-SWAP-USDT", "SUI-SWAP-USDT", "TIA-SWAP-USDT", "SEI-SWAP-USDT", "PEPE-SWAP-USDT",
    "WIF-SWAP-USDT", "BONK-SWAP-USDT", "SHIB-SWAP-USDT", "TRX-SWAP-USDT", "TON-SWAP-USDT",
    "ICP-SWAP-USDT", "AAVE-SWAP-USDT", "MKR-SWAP-USDT", "CRV-SWAP-USDT", "LDO-SWAP-USDT",
    "RUNE-SWAP-USDT", "FTM-SWAP-USDT", "SAND-SWAP-USDT", "MANA-SWAP-USDT", "AXS-SWAP-USDT",
    "GALA-SWAP-USDT", "IMX-SWAP-USDT", "RENDER-SWAP-USDT", "FET-SWAP-USDT", "TAO-SWAP-USDT",
    "WLD-SWAP-USDT", "JUP-SWAP-USDT", "PYTH-SWAP-USDT", "JTO-SWAP-USDT", "ORDI-SWAP-USDT",
    "STX-SWAP-USDT", "CFX-SWAP-USDT", "ROSE-SWAP-USDT", "KAS-SWAP-USDT", "HBAR-SWAP-USDT",
    "VET-SWAP-USDT", "ALGO-SWAP-USDT", "XTZ-SWAP-USDT", "EOS-SWAP-USDT", "XLM-SWAP-USDT",
    "BCH-SWAP-USDT", "BSV-SWAP-USDT", "ZEC-SWAP-USDT", "DASH-SWAP-USDT", "XMR-SWAP-USDT",
    "COMP-SWAP-USDT", "SNX-SWAP-USDT", "SUSHI-SWAP-USDT", "YFI-SWAP-USDT", "1INCH-SWAP-USDT",
    "GRT-SWAP-USDT", "ENJ-SWAP-USDT", "CHZ-SWAP-USDT", "BAT-SWAP-USDT", "ZRX-SWAP-USDT",
    "ANKR-SWAP-USDT", "ZIL-SWAP-USDT", "IOTA-SWAP-USDT", "NEO-SWAP-USDT", "QTUM-SWAP-USDT",
    "ONT-SWAP-USDT", "IOST-SWAP-USDT", "THETA-SWAP-USDT", "TFUEL-SWAP-USDT", "KAVA-SWAP-USDT",
    "BAND-SWAP-USDT", "RLC-SWAP-USDT", "STORJ-SWAP-USDT", "SKL-SWAP-USDT", "CELR-SWAP-USDT",
    "CTSI-SWAP-USDT", "API3-SWAP-USDT", "MASK-SWAP-USDT", "LPT-SWAP-USDT", "AUDIO-SWAP-USDT",
    "ENS-SWAP-USDT", "BLUR-SWAP-USDT", "ID-SWAP-USDT", "EDU-SWAP-USDT", "ARKM-SWAP-USDT",
]


def fetch_klines(symbol: str, interval: str = "15m", limit: int = 300) -> pd.DataFrame:
    url = f"{BASE_URL}/quote/v1/klines"
    params = {"symbol": symbol, "interval": interval, "limit": limit}
    headers = {"User-Agent": "Mozilla/5.0"}
    response = requests.get(url, params=params, headers=headers, timeout=25)
    response.raise_for_status()
    data = response.json()

    # Toobit returns list of lists (Binance-like) or sometimes wrapped
    if isinstance(data, dict):
        rows = data.get("data") or data.get("result") or []
    else:
        rows = data

    if not rows:
        raise RuntimeError(f"No kline data for {symbol}")

    # Format: [open_time, open, high, low, close, volume, ...]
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
    """Fetch many symbols with light rate-limit protection."""
    results = {}
    errors = {}
    for _, symbol in enumerate(SYMBOLS):
        try:
            results[symbol] = fetch_klines(symbol, interval=interval, limit=limit)
        except Exception as e:
            errors[symbol] = f"{type(e).__name__}: {e}"
        if sleep_sec > 0:
            time.sleep(sleep_sec)
    return results, errors


def fetch_market_data(symbol="BTC-SWAP-USDT", interval="15m", period="3mo", limit=300):
    """Compatibility wrapper for main.py using Toobit klines."""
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
