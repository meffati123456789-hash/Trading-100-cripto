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


def load_seen() -> set:
    if not os.path.exists(STATE_FILE):
        return set()
    with open(STATE_FILE, "r", encoding="utf-8") as f:
        return set(json.load(f))


def save_seen(seen: set) -> None:
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(sorted(seen)[-200:], f, ensure_ascii=False)


def send_result(title: str, message: str) -> None:
    requests.post(
        f"https://ntfy.sh/{RESULT_TOPIC}",
        data=message.encode("utf-8"),
        headers={"Title": title.encode("utf-8")},
        timeout=20,
    )


def run_scanner_and_report() -> None:
    send_result("Toobit Scan", "Scan started...")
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
    seen = load_seen()
    url = f"https://ntfy.sh/{COMMAND_TOPIC}/json?since=2m"
    print(f"Listening for 'scan' on ntfy topic: {COMMAND_TOPIC}")

    while True:
        try:
            resp = requests.get(url, timeout=25)
            resp.raise_for_status()

            for line in resp.text.splitlines():
                if not line.strip():
                    continue
                event = json.loads(line)
                if event.get("event") != "message":
                    continue

                msg_id = str(event.get("id", ""))
                text = str(event.get("message", "")).strip().lower()
                if not msg_id or msg_id in seen:
                    continue

                seen.add(msg_id)
                save_seen(seen)

                if text == "scan":
                    print("Received 'scan' command. Starting main.py...")
                    run_scanner_and_report()

        except Exception as exc:
            print(f"Listener error: {exc}")

        time.sleep(POLL_INTERVAL)


if __name__ == "__main__":
    main()
