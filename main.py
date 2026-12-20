import time

from data_fetcher import fetch_klines, SYMBOLS
from data_quality import check_data_quality
from analyzer import calculate_indicators
from candlesticks import detect_candlestick_patterns
from market_structure import detect_market_structure
from analysis_summary import build_educational_summary
from signal_generator import generate_trading_signal
from notify import send_notification


HTF_INTERVALS = ["4h", "1h"]
SIGNAL_INTERVALS = ["1h", "30m"]
LTF_INTERVAL = "15m"

LIMIT = 300
MIN_QUALITY = 65
MIN_TREND_STRENGTH = 70
MIN_CONFLUENCE = 28
SEND_NEUTRAL = False

# True = فقط یک پیام تست به ntfy می‌فرستد و تمام می‌شود
# بعد از اینکه پیام تست را دیدید، بگذارید False
NTFY_TEST_ONLY = False


def analyze_one(symbol, interval):
    df = fetch_klines(symbol, interval=interval, limit=LIMIT)
    quality = check_data_quality(df)
    if quality["status"] == "ERROR":
        return None, "quality ERROR: {}".format(quality.get("issues"))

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


def higher_tf_bias(dir_4h, dir_1h):
    if dir_4h == dir_1h and dir_4h in ("BUY", "SELL"):
        return dir_4h
    if dir_4h in ("BUY", "SELL") and dir_1h == "NEUTRAL":
        return dir_4h
    if dir_1h in ("BUY", "SELL") and dir_4h == "NEUTRAL":
        return dir_1h
    return "NEUTRAL"


def should_send(report, bias, ltf_dir):
    signal = report["signal"]
    direction = signal.get("direction", "NEUTRAL")
    quality = signal.get("analysis_quality") or 0
    trend_strength = signal.get("trend_strength") or 0

    if direction == "NEUTRAL":
        return False, "NEUTRAL"
    if bias == "NEUTRAL":
        return False, "no HTF bias"
    if direction != bias:
        return False, "against HTF bias ({})".format(bias)
    if ltf_dir in ("BUY", "SELL") and ltf_dir != direction:
        return False, "against LTF 15m ({})".format(ltf_dir)
    if quality < MIN_QUALITY:
        return False, "quality {} < {}".format(quality, MIN_QUALITY)
    if trend_strength <= MIN_TREND_STRENGTH:
        return False, "trend {} <= {}".format(trend_strength, MIN_TREND_STRENGTH)
    return True, "ok"


def enrich_reasons(report, bias, dir_4h, dir_1h, dir_15m):
    signal = report["signal"]
    extra = [
        "HTF bias={}".format(bias),
        "4h={}".format(dir_4h),
        "1h={}".format(dir_1h),
        "15m={}".format(dir_15m),
        "MTF aligned on {}".format(report["interval"]),
    ]
    reasons = list(signal.get("reasons") or [])
    signal["reasons"] = (extra + reasons)[:10]
    report["signal"] = signal
    return report


def main():
    print("Starting Toobit MTF Scalper...")
    print("Symbols: {}".format(len(SYMBOLS)))
    print("HTF: 4h + 1h | Signals: 1h + 30m | Confirm: 15m")
    print(
        "Filters: quality>={}, trend>{}, MTF aligned".format(
            MIN_QUALITY, MIN_TREND_STRENGTH
        )
    )

    if NTFY_TEST_ONLY:
        test_report = {
            "symbol": "TEST-SWAP-USDT",
            "interval": "30m",
            "last_candle_time_utc": "test",
            "signal": {
                "direction": "BUY",
                "entry": 1,
                "stop_loss": 0.9,
                "targets": [1.1],
                "trend_strength": 99,
                "analysis_quality": 99,
                "reasons": ["manual ntfy test"],
            },
        }
        result = send_notification(test_report)
        print("NTFY TEST: {}".format(result))
        print("NTFY_TEST_ONLY=True -> stop after test")
        print("Set NTFY_TEST_ONLY=False after you receive the test message")
        return

    sent = 0
    errors = 0
    skipped = 0

    for i, symbol in enumerate(SYMBOLS, 1):
        try:
            rep_4h, err = analyze_one(symbol, "4h")
            if err:
                print("[{}/{}] {}: SKIP 4h ({})".format(i, len(SYMBOLS), symbol, err))
                errors += 1
                time.sleep(0.1)
                continue

            rep_1h, err = analyze_one(symbol, "1h")
            if err:
                print("[{}/{}] {}: SKIP 1h ({})".format(i, len(SYMBOLS), symbol, err))
                errors += 1
                time.sleep(0.1)
                continue

            rep_30m, err = analyze_one(symbol, "30m")
            if err:
                print("[{}/{}] {}: SKIP 30m ({})".format(i, len(SYMBOLS), symbol, err))
                errors += 1
                time.sleep(0.1)
                continue

            rep_15m, err = analyze_one(symbol, "15m")
            if err:
                dir_15m = "NEUTRAL"
            else:
                dir_15m = direction_of(rep_15m)

            dir_4h = direction_of(rep_4h)
            dir_1h = direction_of(rep_1h)
            bias = higher_tf_bias(dir_4h, dir_1h)

            print(
                "[{}/{}] {}: 4h={} 1h={} 30m={} 15m={} bias={}".format(
                    i,
                    len(SYMBOLS),
                    symbol,
                    dir_4h,
                    dir_1h,
                    direction_of(rep_30m),
                    dir_15m,
                    bias,
                )
            )

            for report in (rep_1h, rep_30m):
                ok, reason = should_send(report, bias, dir_15m)
                interval = report["interval"]
                direction = report["signal"]["direction"]
                trend = report["signal"].get("trend_strength")

                if not ok:
                    skipped += 1
                    print(
                        "   -> {} {} skip ({})".format(interval, direction, reason)
                    )
                    continue

                report = enrich_reasons(report, bias, dir_4h, dir_1h, dir_15m)
                result = send_notification(report)
                sent += 1
                print(
                    "   -> {} {} trend={} SENT ({})".format(
                        interval, direction, trend, result
                    )
                )

            time.sleep(0.2)

        except Exception as e:
            errors += 1
            print(
                "[{}/{}] {}: ERROR {}: {}".format(
                    i, len(SYMBOLS), symbol, type(e).__name__, e
                )
            )
            time.sleep(0.3)

    print("=== SUMMARY ===")
    print("Sent: {}".format(sent))
    print("Skipped: {}".format(skipped))
    print("Errors: {}".format(errors))
    print("=== PROGRAM FINISHED ===")


if __name__ == "__main__":
    main()
