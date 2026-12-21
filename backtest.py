from analyzer import calculate_indicators
from candlesticks import detect_candlestick_patterns
from data_quality import check_data_quality
from market_structure import detect_market_structure
from signal_generator import generate_trading_signal


def run_backtest(
    df,
    fee_pct_per_side=0.06,
    max_hold_bars=12,
    block_size=10,
    target_block_return_pct=1.0,
    max_consecutive_losses=2,
):
    trades = []
    consec_losses = 0
    cooldown_bars = 0

    for i in range(210, len(df) - 1):
        if cooldown_bars > 0:
            cooldown_bars -= 1
            continue

        window_df = df.iloc[: i + 1].reset_index(drop=True)
        quality = check_data_quality(window_df.tail(250))
        if quality["status"] == "ERROR":
            continue

        analyzed, latest = calculate_indicators(window_df)
        valid = analyzed.dropna(subset=["analysis_close"])
        if len(valid) < 50:
            continue

        latest_values = latest.to_dict()
        structure = detect_market_structure(valid.tail(200).reset_index(drop=True))
        patterns = detect_candlestick_patterns(valid.tail(200).reset_index(drop=True))
        signal = generate_trading_signal(latest_values, structure, patterns, quality)

        direction = signal["direction"]
        if direction == "NONE":
            continue

        entry = float(df["Open"].iloc[i + 1])
        atr = float(latest_values.get("ATR_14") or 0.0)
        if atr <= 0 or entry <= 0:
            continue

        sl = entry - atr * 1.2 if direction == "LONG" else entry + atr * 1.2
        tp = entry + atr * 1.0 if direction == "LONG" else entry - atr * 1.0

        exit_price = float(df["Close"].iloc[min(i + max_hold_bars, len(df) - 1)])
        outcome = "TIME_EXIT"

        for j in range(i + 1, min(i + 1 + max_hold_bars, len(df))):
            h = float(df["High"].iloc[j])
            l = float(df["Low"].iloc[j])
            if direction == "LONG":
                if l <= sl:
                    exit_price, outcome = sl, "SL"
                    break
                if h >= tp:
                    exit_price, outcome = tp, "TP"
                    break
            else:
                if h >= sl:
                    exit_price, outcome = sl, "SL"
                    break
                if l <= tp:
                    exit_price, outcome = tp, "TP"
                    break

        gross_ret_pct = (
            ((exit_price - entry) / entry) * 100.0
            if direction == "LONG"
            else ((entry - exit_price) / entry) * 100.0
        )
        net_ret_pct = gross_ret_pct - (2.0 * fee_pct_per_side)
        trades.append({"direction": direction, "outcome": outcome, "net_ret_pct": net_ret_pct})

        if net_ret_pct < 0:
            consec_losses += 1
            if consec_losses >= max_consecutive_losses:
                cooldown_bars = 4
                consec_losses = 0
        else:
            consec_losses = 0

    blocks = []
    for start in range(0, len(trades), block_size):
        chunk = trades[start : start + block_size]
        if len(chunk) < block_size:
            continue
        block_ret = sum(t["net_ret_pct"] for t in chunk)
        wins = sum(1 for t in chunk if t["net_ret_pct"] > 0)
        blocks.append({
            "block": (start // block_size) + 1,
            "trades": len(chunk),
            "win_rate_pct": round((wins / len(chunk)) * 100.0, 2),
            "net_return_pct": round(block_ret, 4),
            "hit_1pct_goal": block_ret >= target_block_return_pct,
        })

    total_trades = len(trades)
    total_wins = sum(1 for t in trades if t["net_ret_pct"] > 0)
    total_net_pct = sum(t["net_ret_pct"] for t in trades)
    goals_hit = sum(1 for b in blocks if b["hit_1pct_goal"])

    return {
        "total_trades": total_trades,
        "overall_win_rate_pct": round((total_wins / total_trades) * 100.0, 2) if total_trades else 0.0,
        "total_net_return_pct": round(total_net_pct, 4),
        "blocks_of_10": blocks,
        "blocks_hitting_1pct_goal": f"{goals_hit}/{len(blocks)}",
    }
    
