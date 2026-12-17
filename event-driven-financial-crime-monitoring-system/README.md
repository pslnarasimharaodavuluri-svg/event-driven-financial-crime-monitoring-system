# Event-Driven Financial Crime Monitoring System

A base project that processes transactions and logins as events and raises alerts for suspicious patterns.

## How to run

1. Install Python 3.8 or newer.
2. Open a terminal in the project folder.
3. Run `python monitor.py`, or `python monitor.py --delay 0.5` to watch events arrive.

## Architecture

events.jsonl -> Event bus -> Detectors -> "alert" events -> Alert handler -> account risk scores and alerts.csv

Detectors subscribe to event types on the bus. To add a rule, write a method in `detectors.py` and subscribe it.

## Rules

| Rule | Trigger |
|---|---|
| LARGE_AMOUNT | 1,000,000 or more |
| STRUCTURING | 3 payments of 900,000 to 999,999 within 24 hours |
| VELOCITY | 5 debits within 10 minutes |
| HIGH_RISK_COUNTRY | transaction in a listed country |
| PASS_THROUGH | 90% of a large credit (500,000+) sent out within 1 hour |
| IMPOSSIBLE_TRAVEL | logins from two countries within 1 hour |

An account's score adds each different rule once, up to 100. HIGH is 80 or more, MEDIUM 50 to 79.

## Limitations

The data, thresholds and country codes are made up. The event bus runs in one program and keeps state in memory, so it restarts from empty. An alert means "needs review", not proof of a crime.

## Possible extensions

Apache Kafka as the event bus, database storage, case management screen, machine learning anomaly detection.
