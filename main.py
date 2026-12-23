import time

from analyzer import calculate_indicators
from backtest import run_backtest
from candlesticks import detect_candlestick_patterns
from data_fetcher import SYMBOLS, fetch_klines
from data_quality import check_data_quality
from market_structure import detect_market_structure
from notify import send_notification
from signal_generator import generate_trading_signal

INTERVAL = "1h"
LIMIT = 300
MIN_SCORE = 75.0
MAX_ALERTS = 5


def analyze_symbol(symbol: str, interval: str = INTERVAL, limit: int = LIMIT):
    df = fetch_klines(symbol=symbol, interval=interval, limit=limit)
    quality = check_data_quality(df)
    if quality["status"] == "ERROR":
        return None, f"{symbol}: data quality ERROR"

    analyzed, latest = calculate_indicators(df)
    valid = analyzed.dropna(subset=["analysis_close"])
    if len(valid) < 50:
        return None, f"{symbol}: not enough valid rows"

    latest_values = latest.to_dict()
    structure = detect_market_structure(valid.tail(200).reset_index(drop=True))
    patterns = detect_candlestick_patterns(valid.tail(200).reset_index(drop=True))
    signal = generate_trading_signal(
        latest=latest_values,
        structure=structure,
        patterns=patterns,
        quality=quality,
    )

    backtest_summary = run_backtest(df)

    report = {
        "symbol": symbol,
        "interval": interval,
        "data_source": "Toobit",
        "last_candle_time_utc": str(latest["timestamp"]),
        "signal": signal,
        "backtest_10_trade_blocks": backtest_summary,
        "market_structure_observation": structure,
        "recent_candlestick_pattern_candidates": patterns[-15:],
        "data_quality": quality,
    }
    return report, None


def main():
    candidates = []
    errors = []

    print(f"Scanning Toobit symbols ({len(SYMBOLS)}) on {INTERVAL} for score > {MIN_SCORE}...")

    for symbol in SYMBOLS:
        try:
            report, err = analyze_symbol(symbol=symbol, interval=INTERVAL, limit=LIMIT)
            if err:
                errors.append(err)
                continue

            signal = report["signal"]
            direction = signal.get("direction")
            score = float(signal.get("score") or 0.0)
            bt = report["backtest_10_trade_blocks"]
            last_reason = (signal.get("reasons") or [""])[-1]

            print(
                f"{symbol} | {direction} | score={score} | "
                f"WR={bt.get('overall_win_rate_pct')}% | 1%Blocks={bt.get('blocks_hitting_1pct_goal')} | "
                f"{last_reason}"
            )

            if direction in ("LONG", "SHORT") and score > MIN_SCORE:
                candidates.append(report)

        except Exception as exc:
            errors.append(f"{symbol}: {type(exc).__name__}: {exc}")

        time.sleep(0.15)

    candidates.sort(
        key=lambda r: (
            float(r["signal"].get("score") or 0.0),
            float(r["backtest_10_trade_blocks"].get("overall_win_rate_pct") or 0.0),
        ),
        reverse=True,
    )

    sent_count = 0
    for report in candidates[:MAX_ALERTS]:
        symbol = report["symbol"]
        notify_status = send_notification(report)
        print(f"NOTIFY ({symbol}, score={report['signal'].get('score')}): {notify_status}")
        sent_count += 1

    if sent_count == 0:
        scanned_ok = len(SYMBOLS) - len(errors)
        summary_report = {
            "symbol": "TOOBIT-SCAN",
            "interval": INTERVAL,
            "last_candle_time_utc": "SUMMARY",
            "signal": {
                "direction": "NONE",
                "entry": "N/A",
                "stop_loss": "N/A",
                "targets": [],
                "trend_strength": 0,
                "analysis_quality": 100,
                "score": 0,
                "reasons": [
                    f"Scanned: {scanned_ok}/{len(SYMBOLS)}",
                    f"Qualifying (> {MIN_SCORE}): 0",
                    f"Errors: {len(errors)}",
                ],
            },
        }
        print("NOTIFY (SUMMARY):", send_notification(summary_report))

    print(f"\nQualifying (> {MIN_SCORE}): {len(candidates)} | Alerts sent: {sent_count}/{MAX_ALERTS}")
    if errors:
        print(f"Skipped/Errors ({len(errors)}):")
        for item in errors[:15]:
            print(f"  - {item}")

    print("\n=== PROGRAM FINISHED ===")


if __name__ == "__main__":
    main()
    
