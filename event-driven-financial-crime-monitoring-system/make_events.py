"""Creates made-up sample events, including some suspicious patterns."""

import json
from datetime import datetime, timedelta

start = datetime(2026, 1, 5, 9, 0, 0)
events = []


def add(minute, account, kind="transaction", country="IN", **extra):
    events.append({"type": kind, "account": account, "country": country,
                   "time": start + timedelta(minutes=minute), **extra})


def txn(minute, account, amount, direction="debit", country="IN"):
    add(minute, account, country=country, amount=amount, direction=direction)


for i, account in enumerate(["ACC01", "ACC02", "ACC03"]):   # normal activity
    txn(i * 7, account, 2500 + i * 400)
    txn(200 + i * 9, account, 1800, "credit")

txn(10, "ACC10", 1_500_000, "credit")                       # pass-through
txn(30, "ACC10", 1_450_000, country="XX")
for i in range(3):                                          # structuring
    txn(40 + i * 60, "ACC20", 950_000 + i * 5000, "credit")
for i in range(6):                                          # velocity
    txn(100 + i, "ACC30", 9000)
add(120, "ACC40", "login")                                  # impossible travel
add(145, "ACC40", "login", "YY")
txn(147, "ACC40", 60_000, country="YY")

events.sort(key=lambda e: e["time"])
with open("events.jsonl", "w") as f:
    for number, event in enumerate(events, start=1):
        event["time"] = event["time"].strftime("%Y-%m-%d %H:%M:%S")
        f.write(json.dumps({"event_id": f"E{number:03}", **event}) + "\n")
