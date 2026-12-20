# notify.py
import requests


def send_notification(report):
    topic = "tobitscalper85"
    signal = report.get("signal", {})
    targets = signal.get("targets") or []
    targets_str = ", ".join(str(t) for t in targets) if targets else "N/A"
    reasons = "\n".join(f"- {r}" for r in signal.get("reasons", [])[:6])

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
    )

    try:
        response = requests.post(
            f"https://ntfy.sh/{topic}",
            data=text.encode("utf-8"),
            headers={
                "Title": f"{report.get('symbol')} {signal.get('direction', 'SIGNAL')}",
                "Tags": "chart_with_upwards_trend",
                "Priority": "default",
            },
            timeout=20,
        )
        if response.status_code >= 300:
            return f"Notify HTTP error: {response.status_code} - {response.text[:300]}"
        return "Notification sent."
    except Exception as error:
        return f"Notify failed: {type(error).__name__}: {error}"
