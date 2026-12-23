# notify.py
import requests


def send_notification(report):
    topic = "tobitscalper85"  #[span_1](start_span)[span_1](end_span)
    report = report or {}
    signal = report.get("signal") or {}  #[span_2](start_span)[span_2](end_span)
    targets = signal.get("targets") or []  #[span_3](start_span)[span_3](end_span)
    targets_str = ", ".join(str(t) for t in targets) if targets else "N/A"  #[span_4](start_span)[span_4](end_span)
    reasons = "\n".join(f"- {r}" for r in (signal.get("reasons") or [])[:6])  #[span_5](start_span)[span_5](end_span)

    symbol = str(report.get("symbol") or "SIGNAL").replace("\r", " ").replace("\n", " ")
    direction = str(signal.get("direction") or "SIGNAL").replace("\r", " ").replace("\n", " ")

    text = (
        f"{report.get('symbol')} {report.get('interval')}\n"  #[span_6](start_span)[span_6](end_span)
        f"زمان: {report.get('last_candle_time_utc')}\n"  #[span_7](start_span)[span_7](end_span)
        f"جهت: {signal.get('direction', 'N/A')}\n"  #[span_8](start_span)[span_8](end_span)
        f"ورود: {signal.get('entry', 'N/A')}\n"  #[span_9](start_span)[span_9](end_span)
        f"استاپ: {signal.get('stop_loss', 'N/A')}\n"  #[span_10](start_span)[span_10](end_span)
        f"اهداف: {targets_str}\n"  #[span_11](start_span)[span_11](end_span)
        f"قدرت روند: {signal.get('trend_strength', 'N/A')}/100\n"  #[span_12](start_span)[span_12](end_span)
        f"کیفیت: {signal.get('analysis_quality', 'N/A')}/100\n"  #[span_13](start_span)[span_13](end_span)
        f"{reasons}"  #[span_14](start_span)[span_14](end_span)
    )

    try:
        response = requests.post(
            f"https://ntfy.sh/{topic}",  #[span_15](start_span)[span_15](end_span)
            data=text.encode("utf-8"),  #[span_16](start_span)[span_16](end_span)
            headers={
                "Title": f"{symbol} {direction}",  #[span_17](start_span)[span_17](end_span)
                "Tags": "chart_with_upwards_trend",  #[span_18](start_span)[span_18](end_span)
                "Priority": "default",  #[span_19](start_span)[span_19](end_span)
            },
            timeout=20,  #[span_20](start_span)[span_20](end_span)
        )
        if response.status_code >= 300:
            return f"Notify HTTP error: {response.status_code} - {response.text[:300]}"  #[span_21](start_span)[span_21](end_span)
        return "Notification sent."  #[span_22](start_span)[span_22](end_span)
    except Exception as error:
        return f"Notify failed: {type(error).__name__}: {error}"  #[span_23](start_span)[span_23](end_span)
    votes = signal.get("votes", 0)
    votes_req = signal.get("votes_required", 3)
    # در متن پیام:
    f"شروط اجراشده: {votes}/{votes_req}"
