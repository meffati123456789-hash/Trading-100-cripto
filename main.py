import time

from data_fetcher import fetch_klines, SYMBOLS
from data_quality import check_data_quality
from analyzer import calculate_indicators
from candlesticks import detect_candlestick_patterns
from market_structure import detect_market_structure
from analysis_summary import build_educational_summary
from signal_generator import generate_trading_signal
from notify import send_notification


# تایم‌فریم‌ها
HTF_INTERVALS = ["4h", "1h"]      # روند اصلی
SIGNAL_INTERVALS = ["1h", "30m"]  # سیگنال ارسالی
LTF_INTERVAL = "15m"              # تأیید کمکی

LIMIT = 300
MIN_QUALITY = 65
MIN_TREND_STRENGTH = 70
MIN_CONFLUENCE = 28
SEND_NEUTRAL = False


def analyze_one(symbol: str, interval: str):
    df = fetch_klines(symbol, interval=interval, limit=LIMIT)
    quality = check_data_quality(df)
    if quality["status"] == "ERROR":
        return None, f"quality ERROR: {quality.get('issues')}"

    analyzed, latest = calculate_indicators(df)
    valid = analyzed.dropna(subset=["analysis_close"])
    latest_values = latest.to_dict()

    summary = build_educational_summary(latest_values)
    structure = detect_market_structure(valid.tail(200).reset_index(drop=True))
    patterns = detect_candlestick_patterns(valid.tail(200).reset_index(drop=True))
    signal = generate_trading_signal(
        latest=latest_values,
        structure=structure,
        patterns=patterns,
        quality=quality,
        min_confluence=MIN_CONFLUENCE,
    )

    report = {
        "symbol": symbol,
        "interval": interval,
        "data_source": "Toobit Futures",
        "last_candle_time_utc": str(latest["timestamp"]),
        "signal": signal,
        "market_structure_observation": structure,
        "recent_candlestick_pattern_candidates": patterns[-8:],
        "deterministic_educational_summary": summary,
        "data_quality": quality,
    }
    return report, None


def direction_of(report):
    if not report:
        return "NEUTRAL"
    return report.get("signal", {}).get("direction", "NEUTRAL")


def higher_tf_bias(dir_4h: str, dir_1h: str) -> str:
    """
    جهت مجاز برای ورود:
    - اگر 4h و 1h هر دو BUY/SELL → همان جهت
    - اگر 4h جهت‌دار و 1h خنثی → همان 4h
    - اگر 1h جهت‌دار و 4h خنثی → همان 1h
    - اگر مخالف هم → NEUTRAL (ورود ممنوع)
    """
    if dir_4h == dir_1h and dir_4h in ("BUY", "SELL"):
        return dir_4h
    if dir_4h in ("BUY", "SELL") and dir_1h == "NEUTRAL":
        return dir_4h
    if dir_1h in ("BUY", "SELL") and dir_4h == "NEUTRAL":
        return dir_1h
    return "NEUTRAL"


def should_send(report, bias: str, ltf_dir: str) -> tuple[bool, str]:
    signal = report["signal"]
    direction = signal.get("direction", "NEUTRAL")
    quality = signal.get("analysis_quality") or 0
    trend_strength = signal.get("trend_strength") or 0

    if direction == "NEUTRAL":
        return False, "NEUTRAL"
    if bias == "NEUTRAL":
        return False, "no HTF bias"
    if direction != bias:
        return False, f"against HTF bias ({bias})"
    # 15m نباید قویاً مخالف باشد
    if ltf_dir in ("BUY", "SELL") and ltf_dir != direction:
        return False, f"against LTF 15m ({ltf_dir})"
    if quality < MIN_QUALITY:
        return False, f"quality {quality} < {MIN_QUALITY}"
    if trend_strength <= MIN_TREND_STRENGTH:
        return False, f"trend {trend_strength} <= {MIN_TREND_STRENGTH}"
    return True, "ok"


def enrich_reasons(report, bias: str, dir_4h: str, dir_1h: str, dir_15m: str):
    signal = report["signal"]
    extra = [
        f"HTF bias={bias}",
        f"4h={dir_4h}",
        f"1h={dir_1h}",
        f"15m={dir_15m}",
        f"MTF aligned on {report['interval']}",
    ]
    reasons = list(signal.get("reasons") or [])
    signal["reasons"] = (extra + reasons)[:10]
    report["signal"] = signal
    return report


def main():
    print("Starting Toobit M
