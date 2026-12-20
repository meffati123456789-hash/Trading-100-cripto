import time

from data_fetcher import fetch_klines, SYMBOLS
from data_quality import check_data_quality
from analyzer import calculate_indicators
from candlesticks import detect_candlestick_patterns
from market_structure import detect_market_structure
from analysis_summary import build_educational_summary
from signal_generator import generate_trading_signal
from notify import send_notification


INTERVAL = "15m"
LIMIT = 300
MIN_QUALITY = 65
MIN_TREND_STRENGTH = 95
SEND_NEUTRAL = False


def analyze_one(symbol: str):
    df = fetch_klines(symbol, interval=INTERVAL, limit=LIMIT)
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
        min_confluence=28,
    )

    report = {
        "symbol": symbol,
        "interval": INTERVAL,
        "data_source": "Toobit Futures",
        "last_candle_time_utc": str(latest["timestamp"]),
        "signal": signal,
        "market_structure_observation": structure,
        "recent_candlestick_pattern_candidates": patterns[-8:],
        "deterministic_educational_summary": summary,
        "data_quality": quality,
    }
    return report, None


def main():
    print("Starting Toobit Futures Scalper Analyzer...")
    print(f"Symbols: {len(SYMBOLS)} | Interval: {INTERVAL}")
    print(f"Filters: quality>={MIN_QUALITY}, trend_strength>{MIN_TREND_STRENGTH}")

    sent = 0
    errors = 0
    neutrals = 0
    weak_trend = 0

    for i, symbol in enumerate(SYMBOLS, 1):
        try:
            report, err = analyze_one(symbol)
            if err:
                print(f"[{i}/{len(SYMBOLS)}] {symbol}: SKIP ({err})")
                errors += 1
                continue

            direction = report["signal"]["direction"]
            quality = report["signal"]["analysis_quality"]
            trend_strength = report["signal"].get("trend_strength") or 0

            if direction == "NEUTRAL" and not SEND_NEUTRAL:
                neutrals += 1
                print(f"[{i}/{len(SYMBOLS)}] {symbol}: NEUTRAL (skip notify)")
            elif quality < MIN_QUALITY:
                print(
                    f"[{i}/{len(SYMBOLS)}] {symbol}: {direction} "
                    f"quality={quality} < {MIN_QUALITY} (skip)"
                )
            elif trend_strength <= MIN_TREND_STRENGTH:
                weak_trend += 1
                print(
                    f"[{i}/{len(SYMBOLS)}] {symbol}: {direction} "
                    f"trend={trend_strength} <= {MIN_TREND_STRENGTH} (skip)"
                )
            else:
                result = send_notification(report)
                sent += 1
                print(
                    f"[{i}/{len(SYMBOLS)}] {symbol}: {direction} "
                    f"trend={trend_strength} quality={quality} -> {result}"
                )

            time.sleep(0.15)

        except Exception as e:
            errors += 1
            print(f"[{i}/{len(SYMBOLS)}] {symbol}: ERROR {type(e).__name__}: {e}")
            time.sleep(0.3)

    print("\n=== SUMMARY ===")
    print(f"Sent: {sent}")
    print(f"Neutral skipped: {neutrals}")
    print(f"Weak trend skipped: {weak_trend}")
    print(f"Errors: {errors}")
    print("=== PROGRAM FINISHED ===")


if __name__ == "__main__":
    main()
