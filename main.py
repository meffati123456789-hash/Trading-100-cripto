def main():
    print("Starting Toobit MTF Scalper...")
    print(f"Symbols: {len(SYMBOLS)}")
    print("HTF: 4h + 1h | Signals: 1h + 30m | Confirm: 15m")
    print(f"Filters: quality>={MIN_QUALITY}, trend>{MIN_TREND_STRENGTH}, MTF aligned")

    sent = 0
    errors = 0
    skipped = 0

    for i, symbol in enumerate(SYMBOLS, 1):
        try:
            rep_4h, err = analyze_one(symbol, "4h")
            if err:
                print(f"[{i}/{len(SYMBOLS)}] {symbol}: SKIP 4h ({err})")
                errors += 1
                time.sleep(0.1)
                continue

            rep_1h, err = analyze_one(symbol, "1h")
            if err:
                print(f"[{i}/{len(SYMBOLS)}] {symbol}: SKIP 1h ({err})")
                errors += 1
                time.sleep(0.1)
                continue

            rep_30m, err = analyze_one(symbol, "30m")
            if err:
                print(f"[{i}/{len(SYMBOLS)}] {symbol}: SKIP 30m ({err})")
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
                f"[{i}/{len(SYMBOLS)}] {symbol}: "
                f"4h={dir_4h} 1h={dir_1h} 30m={direction_of(rep_30m)} "
                f"15m={dir_15m} bias={bias}"
            )

            for report in (rep_1h, rep_30m):
                ok, reason = should_send(report, bias, dir_15m)
                interval = report["interval"]
                direction = report["signal"]["direction"]
                trend = report["signal"].get("trend_strength")

                if not ok:
                    skipped += 1
                    print(f"   -> {interval} {direction} skip ({reason})")
                    continue

                report = enrich_reasons(report, bias, dir_4h, dir_1h, dir_15m)
                result = send_notification(report)
                sent += 1
                print(f"   -> {interval} {direction} trend={trend} SENT ({result})")

            time.sleep(0.2)

        except Exception as e:
            errors += 1
            print(f"[{i}/{len(SYMBOLS)}] {symbol}: ERROR {type(e).__name__}: {e}")
            time.sleep(0.3)

    print("=== SUMMARY ===")
    print(f"Sent: {sent}")
    print(f"Skipped: {skipped}")
    print(f"Errors: {errors}")
    print("=== PROGRAM FINISHED ===")
