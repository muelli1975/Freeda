"""Only inspect new Freeda crash reports on the ephemeral macOS test runner."""
import json
from pathlib import Path
import sys
import time


def check(reports, start):
    failures = []
    for path in reports.glob("Freeda*"):
        if path.suffix not in (".ips", ".crash") or path.stat().st_mtime < start:
            continue
        failures.append(path.suffix)
        if path.suffix == ".ips":
            try:
                data = json.loads(path.read_text(encoding="utf-8").split("\n", 1)[1])
                print("Freeda crash", data.get("exception", {}).get("type"),
                      data.get("termination", {}).get("signal"))
                for thread in data.get("threads", []):
                    if thread.get("triggered"):
                        print("Crashed thread", [f.get("symbol") for f in thread.get("frames", [])[:10]])
            except (OSError, ValueError, IndexError, AttributeError):
                print("Freeda crash report could not be decoded")
    if failures:
        raise SystemExit(f"New Freeda crash reports: {len(failures)}")
    print("No new Freeda crash reports")


if __name__ == "__main__":
    marker = Path(sys.argv[1])
    if marker.is_file():
        time.sleep(3)
        check(Path.home() / "Library/Logs/DiagnosticReports", marker.stat().st_mtime)
