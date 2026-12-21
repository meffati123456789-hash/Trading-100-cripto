import json
import time

from analyzer import calculate_indicators
from backtest import run_backtest
from candlesticks import detect_candlestick_patterns
from data_fetcher import SYMBOLS, fetch_klines
from data_quality import check_data_quality
from market_structure import detect_market_structure
from notify import send_notification
from signal_generator import generate_trading_signal


def analyze_symbol(symbol: str, interval: str = "1h", limit: int = 300):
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
    interval = "1h"
    limit = 300
    max_alerts = 5  # جلوگیری از اسپم شدن نوتیفیکیشن در یک اجرا
    sent_count = 0
    errors = []

    print(f"Starting Toobit Scanner ({len(SYMBOLS)} symbols)...")

    for symbol in SYMBOLS:
        try:
            report, err = analyze_symbol(symbol=symbol, interval=interval, limit=limit)
            if err:
                errors.append(err)
                continue

            signal = report["signal"]
            direction = signal.get("direction")
            bt = report["backtest_10_trade_blocks"]
            print(
                f"{symbol} | {direction} | WR={bt.get('overall_win_rate_pct')}% | "
                f"1%Blocks={bt.get('blocks_hitting_1pct_goal')}"
            )

            if direction in ("LONG", "SHORT") and sent_count < max_alerts:
                notify_status = send_notification(report)
                print(f"  -> NOTIFY ({symbol}): {notify_status}")
                sent_count += 1

        except Exception as exc:
            errors.append(f"{symbol}: {type(exc).__name__}: {exc}")

        time.sleep(0.15)

    print(f"\nAlerts sent: {sent_count}/{max_alerts}")
    if errors:
        print(f"Skipped/Errors ({len(errors)}):")
        for item in errors[:15]:
            print(f"  - {item}")

    print("\n=== PROGRAM FINISHED ===")


if __name__ == "__main__":
    main()
