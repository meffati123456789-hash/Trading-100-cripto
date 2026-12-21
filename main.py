import json

from analyzer import calculate_indicators
from backtest import run_backtest
from candlesticks import detect_candlestick_patterns
from data_fetcher import fetch_market_data
from data_quality import check_data_quality
from market_structure import detect_market_structure
from notify import send_notification
from signal_generator import generate_trading_signal


def main():
    symbol = "GC=F"  #[span_31](start_span)[span_31](end_span)
    interval = "1h"  #[span_32](start_span)[span_32](end_span)

    print("Starting Gold Analyzer...")  #[span_33](start_span)[span_33](end_span)

    df = fetch_market_data(
        symbol=symbol,
        interval=interval,
        period="3mo",
        limit=500,
    )  #[span_34](start_span)[span_34](end_span)[span_35](start_span)[span_35](end_span)

    quality = check_data_quality(df)  #[span_36](start_span)[span_36](end_span)[span_37](start_span)[span_37](end_span)
    print("\n=== DATA QUALITY ===")  #[span_38](start_span)[span_38](end_span)
    print(json.dumps(quality, indent=2))  #[span_39](start_span)[span_39](end_span)[span_40](start_span)[span_40](end_span)

    if quality["status"] == "ERROR":  #[span_41](start_span)[span_41](end_span)[span_42](start_span)[span_42](end_span)
        raise RuntimeError("Data quality check failed; analysis stopped.")  #[span_43](start_span)[span_43](end_span)

    analyzed, latest = calculate_indicators(df)  #[span_44](start_span)[span_44](end_span)[span_45](start_span)[span_45](end_span)
    valid = analyzed.dropna(subset=["analysis_close"])  #[span_46](start_span)[span_46](end_span)[span_47](start_span)[span_47](end_span)
    latest_values = latest.to_dict()  #[span_48](start_span)[span_48](end_span)

    structure = detect_market_structure(valid.tail(200).reset_index(drop=True))  #[span_49](start_span)[span_49](end_span)[span_50](start_span)[span_50](end_span)
    patterns = detect_candlestick_patterns(valid.tail(200).reset_index(drop=True))  #[span_51](start_span)[span_51](end_span)[span_52](start_span)[span_52](end_span)
    signal = generate_trading_signal(
        latest=latest_values,
        structure=structure,
        patterns=patterns,
        quality=quality,
    )  #[span_53](start_span)[span_53](end_span)[span_54](start_span)[span_54](end_span)

    backtest_summary = run_backtest(df)

    report = {
        "symbol": symbol,
        "interval": interval,
        "data_source": "Yahoo Finance",
        "important_note": (
            "GC=F is a gold futures data symbol and may differ "
            "from a broker's XAUUSD spot feed."
        ),
        "last_candle_time_utc": str(latest["timestamp"]),
        "signal": signal,
        "backtest_10_trade_blocks": backtest_summary,
        "market_structure_observation": structure,
        "recent_candlestick_pattern_candidates": patterns[-15:],
        "data_quality": quality,
    }  #[span_55](start_span)[span_55](end_span)[span_56](start_span)[span_56](end_span)[span_57](start_span)[span_57](end_span)[span_58](start_span)[span_58](end_span)[span_59](start_span)[span_59](end_span)[span_60](start_span)[span_60](end_span)[span_61](start_span)[span_61](end_span)

    print("\n=== SIGNAL ===")  #[span_62](start_span)[span_62](end_span)
    print(json.dumps(signal, indent=2, ensure_ascii=False, default=str))  #[span_63](start_span)[span_63](end_span)[span_64](start_span)[span_64](end_span)

    print("\n=== BACKTEST (10-TRADE BLOCKS) ===")
    print(json.dumps(backtest_summary, indent=2, ensure_ascii=False))

    print("\n=== NOTIFY ===")  #[span_65](start_span)[span_65](end_span)
    print(send_notification(report))  #[span_66](start_span)[span_66](end_span)[span_67](start_span)[span_67](end_span)

    print("\n=== PROGRAM FINISHED ===")  #[span_68](start_span)[span_68](end_span)


if __name__ == "__main__":
    main()  #[span_69](start_span)[span_69](end_span)
