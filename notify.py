import os
import requests


def send_notification(report):
    topic = os.getenv("NTFY_TOPIC")  #[span_20](start_span)[span_20](end_span)
    if not topic:
        return "Notify skipped: NTFY_TOPIC is missing."  #[span_21](start_span)[span_21](end_span)

    signal = report.get("signal", {})  #[span_22](start_span)[span_22](end_span)
    targets = signal.get("targets") or []  #[span_23](start_span)[span_23](end_span)
    targets_str = ", ".join(str(t) for t in targets) if targets else "N/A"  #[span_24](start_span)[span_24](end_span)
    reasons = "\n".join(f"- {r}" for r in signal.get("reasons", [])[:6])  #[span_25](start_span)[span_25](end_span)

    text = (
        f"{report.get('symbol')} {report.get('interval')}\n"
        f"زمان: {report.get('last_candle_time_utc')}\n"
        f"جهت: {signal.get('direction', 'N/A')}\n"
        f"ورود: {signal.get('entry', 'N/A')}\n"
        f"استاپ: {signal.get('stop_loss', 'N/A')}\n"
        f"اهداف: {targets_str}\n"
        f"قدرت روند: {signal.get('trend_strength', 'N/A')}/100\n"
        f"کیفیت: {signal.get('analysis_quality', 'N/A')}/100\n"
        f"{reasons}"
    )  #[span_26](start_span)[span_26](end_span)

    try:
        response = requests.post(
            f"https://ntfy.sh/{topic}",
            data=text.encode("utf-8"),
            headers={
                "Title": f"GOLD {signal.get('direction', 'SIGNAL')}",
                "Tags": "chart_with_upwards_trend",
            },
            timeout=20,
        )  #[span_27](start_span)[span_27](end_span)
        if response.status_code >= 300:
            return f"Notify HTTP error: {response.status_code} - {response.text[:300]}"  #[span_28](start_span)[span_28](end_span)
        return "Notification sent."  #[span_29](start_span)[span_29](end_span)
    except Exception as error:
        return f"Notify failed: {type(error).__name__}: {error}"  #[span_30](start_span)[span_30](end_span)
