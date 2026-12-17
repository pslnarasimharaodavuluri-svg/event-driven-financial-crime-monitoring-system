"""Detection rules. Each one reacts to events and publishes alerts.

Thresholds are examples only, not legal or regulatory limits.
"""

from collections import defaultdict, deque
from datetime import timedelta

LARGE_AMOUNT = 1_000_000
STRUCTURING_FLOOR = 900_000        # just under LARGE_AMOUNT
STRUCTURING_COUNT = 3              # within 24 hours
VELOCITY_COUNT = 5                 # debits within 10 minutes
HIGH_RISK_COUNTRIES = {"XX", "YY"}  # made-up country codes
TRAVEL_WINDOW = timedelta(hours=1)
PASS_THROUGH_SHARE = 0.9           # share of a large credit sent out again


class Detectors:
    def __init__(self, bus):
        self.bus = bus
        self.near_limit = defaultdict(deque)
        self.debits = defaultdict(deque)
        self.credits = defaultdict(deque)
        self.last_login = {}

        for rule in (self.large_amount, self.structuring, self.velocity,
                     self.high_risk_country, self.pass_through):
            bus.subscribe("transaction", rule)
        bus.subscribe("login", self.impossible_travel)

    def alert(self, event, rule, score, reason):
        self.bus.publish("alert", {
            "event_id": event["event_id"], "time": event["time"],
            "account": event["account"], "rule": rule,
            "score": score, "reason": reason})

    @staticmethod
    def keep_recent(window, now, period):
        while window and now - window[0][0] > period:
            window.popleft()

    def large_amount(self, e):
        if e["amount"] >= LARGE_AMOUNT:
            self.alert(e, "LARGE_AMOUNT", 40, f"amount {e['amount']:,.0f}")

    def structuring(self, e):
        """Several payments just below the large-amount limit."""
        if not STRUCTURING_FLOOR <= e["amount"] < LARGE_AMOUNT:
            return
        window = self.near_limit[e["account"]]
        window.append((e["time"], e["amount"]))
        self.keep_recent(window, e["time"], timedelta(hours=24))
        if len(window) >= STRUCTURING_COUNT:
            self.alert(e, "STRUCTURING", 70,
                       f"{len(window)} payments just under the limit in 24h")

    def velocity(self, e):
        if e["direction"] != "debit":
            return
        window = self.debits[e["account"]]
        window.append((e["time"], e["amount"]))
        self.keep_recent(window, e["time"], timedelta(minutes=10))
        if len(window) >= VELOCITY_COUNT:
            self.alert(e, "VELOCITY", 50, f"{len(window)} debits in 10 minutes")

    def high_risk_country(self, e):
        if e["country"] in HIGH_RISK_COUNTRIES:
            self.alert(e, "HIGH_RISK_COUNTRY", 40, f"country {e['country']}")

    def pass_through(self, e):
        """Large money comes in and most of it leaves within an hour."""
        window = self.credits[e["account"]]
        self.keep_recent(window, e["time"], timedelta(hours=1))
        if e["direction"] == "credit":
            if e["amount"] >= LARGE_AMOUNT / 2:
                window.append([e["time"], e["amount"], 0.0])
            return
        for credit in window:
            credit[2] += e["amount"]
            if credit[2] >= PASS_THROUGH_SHARE * credit[1]:
                self.alert(e, "PASS_THROUGH", 60,
                           f"most of a {credit[1]:,.0f} credit left within 1h")
                window.remove(credit)
                break

    def impossible_travel(self, e):
        previous = self.last_login.get(e["account"])
        self.last_login[e["account"]] = e
        if (previous and previous["country"] != e["country"]
                and e["time"] - previous["time"] <= TRAVEL_WINDOW):
            self.alert(e, "IMPOSSIBLE_TRAVEL", 60,
                       f"login from {previous['country']} then {e['country']} "
                       "within 1h")
