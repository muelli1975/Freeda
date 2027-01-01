"""Only inspect new Freeda crash reports on the ephemeral macOS test runner."""
import json
from pathlib import Path
import sys
import time


def describe(path):
    # IPS files can contain a JSON metadata line before the detailed report.
    text = path.read_text(encoding="utf-8").strip()
    first, end = json.JSONDecoder().raw_decode(text)
    payload = text[end:].strip()
    data = json.loads(payload) if payload else first
    print("Freeda crash", data.get("exception", {}).get("type"),
          data.get("termination", {}).get("signal"))
    # Log process and time, never the full report, user paths or environment.
    print("Process and timestamps", data.get("pid"), data.get("procLaunch"),
          data.get("captureTime"))
    for index, thread in enumerate(data.get("threads", [])):
        if thread.get("triggered") or data.get("faultingThread") == index:
            print("Crashed thread", index, [frame.get("symbol")
                  for frame in thread.get("frames", [])[:10]])


def check(reports, start):
    failures = 0
    for path in reports.glob("Freeda*"):
        if path.suffix not in (".ips", ".crash") or path.stat().st_mtime < start:
            continue
        failures += 1
        if path.suffix == ".ips":
            try:
                describe(path)
            except (OSError, ValueError, IndexError, AttributeError, TypeError):
                print("Freeda crash report could not be decoded")
    if failures:
        raise SystemExit(f"New Freeda crash reports: {failures}")
    print("No new Freeda crash reports")


if __name__ == "__main__":
    marker = Path(sys.argv[1])
    if not marker.is_file():
        raise SystemExit("Missing Freeda launch timestamp")
    time.sleep(3)
    check(Path.home() / "Library/Logs/DiagnosticReports", marker.stat().st_mtime)
