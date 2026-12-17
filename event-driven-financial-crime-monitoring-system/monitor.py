"""Event-Driven Financial Crime Monitoring System (base project).

Run:            python monitor.py
Replay slowly:  python monitor.py --delay 0.5
Needs Python 3.8 or newer. No external libraries.
"""

import argparse
import csv
import json
import math
import time
from collections import defaultdict
from datetime import datetime
from pathlib import Path

from detectors import Detectors
from event_bus import EventBus

BASE_DIR = Path(__file__).resolve().parent


def parse_event(line):
    """Turn one JSON line into a checked event."""
    e = json.loads(line)
    for field in ("event_id", "type", "time", "account", "country"):
        if not e.get(field):
            raise ValueError(f"missing {field}")
    e["time"] = datetime.strptime(e["time"], "%Y-%m-%d %H:%M:%S")
    e["country"] = e["country"].upper()
    if e["type"] == "transaction":
        e["amount"] = float(e["amount"])
        if not math.isfinite(e["amount"]) or e["amount"] <= 0:
            raise ValueError("amount must be a positive number")
        if e.get("direction") not in ("credit", "debit"):
            raise ValueError("direction must be credit or debit")
    elif e["type"] != "login":
        raise ValueError(f"unknown event type {e['type']}")
    return e


def risk_level(score):
    return "HIGH" if score >= 80 else "MEDIUM" if score >= 50 else "LOW"


def run(events_file, output_dir=BASE_DIR, delay=0.0):
    """Process events one at a time. Events must be in time order."""
    bus = EventBus()
    Detectors(bus)
    alerts, seen, rejected = [], set(), []
    # account -> {rule: highest score}, so repeats do not inflate the score
    cases = defaultdict(dict)

    def on_alert(a):
        alerts.append(a)
        cases[a["account"]][a["rule"]] = a["score"]
        print(f"ALERT {a['time']:%H:%M:%S} {a['account']} "
              f"{a['rule']}: {a['reason']}")

    bus.subscribe("alert", on_alert)

    last_time = None
    with open(events_file, encoding="utf-8") as f:
        for number, line in enumerate(f, start=1):
            if not line.strip():
                continue
            try:
                event = parse_event(line)
                if event["event_id"] in seen:
                    raise ValueError("duplicate event")
                if last_time and event["time"] < last_time:
                    raise ValueError("event is out of time order")
            except (ValueError, TypeError, KeyError, AttributeError) as error:
                rejected.append(f"line {number}: {error}")
                continue
            seen.add(event["event_id"])
            last_time = event["time"]
            bus.publish(event["type"], event)
            bus.run()
            time.sleep(delay)

    ranked = sorted(
        ((min(100, sum(r.values())), account, sorted(r))
         for account, r in cases.items()), reverse=True)

    print(f"\nEvents processed: {len(seen)}   Alerts: {len(alerts)}")
    for message in rejected + bus.errors:
        print(f"Skipped - {message}")
    print("\n=== Accounts to investigate ===")
    for score, account, rules in ranked:
        print(f"{account:<8} score {score:>3}  {risk_level(score):<6} "
              f"{', '.join(rules)}")

    with open(Path(output_dir) / "alerts.csv", "w", newline="",
              encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=[
            "event_id", "time", "account", "rule", "score", "reason"])
        writer.writeheader()
        writer.writerows(alerts)
    print("\nAlerts saved to alerts.csv")
    return alerts, ranked


def main():
    parser = argparse.ArgumentParser(description="Financial crime monitor")
    parser.add_argument("--events", default=BASE_DIR / "events.jsonl")
    parser.add_argument("--delay", type=float, default=0.0,
                        help="seconds to wait between events")
    args = parser.parse_args()
    try:
        run(args.events, delay=max(0.0, args.delay))
    except OSError as error:
        print(f"Error: {error}")
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
