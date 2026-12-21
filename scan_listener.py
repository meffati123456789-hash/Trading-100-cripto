import json
import os
import subprocess
import sys
import time
import requests

COMMAND_TOPIC = os.getenv("NTFY_CMD_TOPIC", "toobit-scan-cmd")
RESULT_TOPIC = os.getenv("NTFY_RESULT_TOPIC", "toobit-scan-result")
STATE_FILE = "seen_scan_cmds.json"
POLL_INTERVAL = 5
AUTO_SCAN_INTERVAL = int(os.getenv("AUTO_SCAN_INTERVAL", str(20 * 60)))  # 20 minutes


def load_seen() -> set:
    if not os.path.exists(STATE_FILE):
        return set()
    with open(STATE_FILE, "r", encoding="utf-8") as f:
        return set(json.load(f))


def save_seen(seen: set) -> None:
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(sorted(seen)[-200:], f, ensure_ascii=False)


def send_result(title: str, message: str) -> None:
    try:
        requests.post(
            f"https://ntfy.sh/{RESULT_TOPIC}",
            data=message.encode("utf-8"),
            headers={"Title": title.encode("utf-8")},
            timeout=20,
        )
    except Exception as exc:
        print(f"Notify error: {exc}")


def run_scanner_and_report(trigger: str = "auto-20m") -> None:
    send_result("Toobit Scan", f"Scan started ({trigger})...")
    proc = subprocess.run(
        [sys.executable, "main.py"],
        capture_output=True,
        text=True,
        timeout=900,
    )

    lines = [ln.strip() for ln in proc.stdout.splitlines() if ln.strip()]
    qualifying = [
        ln for ln in lines
        if "| LONG |" in ln or "| SHORT |" in ln
    ]
    summary = next((ln for ln in reversed(lines) if ln.startswith("Qualifying ")), "")

    body = "\n".join([
        f"Trigger: {trigger}",
        f"Exit code: {proc.returncode}",
        summary or "No summary line",
        "",
        "Top signals:",
        *(qualifying[:10] or ["None"]),
    ])

    if proc.returncode != 0 and proc.stderr:
        body += f"\n\nSTDERR:\n{proc.stderr[-800:]}"

    send_result("Toobit Scan Result", body[:3800])


def main() -> None:
    print(
        f"Auto scan mode active on topic '{RESULT_TOPIC}' "
        f"(every {AUTO_SCAN_INTERVAL}s). Manual 'scan' listener disabled."
    )

    while True:
        start = time.monotonic()
        try:
            print("Starting scheduled 20m scan via main.py...")
            run_scanner_and_report(trigger="auto-20m")
        except Exception as exc:
            print(f"Auto scan loop error: {exc}")

        elapsed = time.monotonic() - start
        sleep_for = max(0.0, AUTO_SCAN_INTERVAL - elapsed)
        print(f"Next scan in {sleep_for:.1f}s...")
        time.sleep(sleep_for)


if __name__ == "__main__":
    main()
