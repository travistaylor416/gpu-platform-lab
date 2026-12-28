#!/usr/bin/env python3
"""Sends steady traffic to the app so the dashboard has something to show."""
import argparse
import collections
import json
import random
import time
import urllib.error
import urllib.request

# Made-up tickets. Never put real work tickets in this repo.
TICKETS = [
    "GPU 3 reports Xid 79 and NVLink errors",
    "Switch port is down, replaced the optic",
    "PSU 2 failed on the PDU B side",
    "NVMe disk missing from the RAID volume",
    "Fan failure and high temperature on node 12",
    "Please update my badge photo",
]

p = argparse.ArgumentParser()
p.add_argument("--url", default="http://localhost:8080/predict")
p.add_argument("--seconds", type=int, default=240)
p.add_argument("--rps", type=float, default=10)
a = p.parse_args()

counts = collections.Counter()
end = time.monotonic() + a.seconds
print(f"Sending about {a.rps:g} requests/second for {a.seconds}s. Ctrl+C stops it.")
try:
    while time.monotonic() < end:
        req = urllib.request.Request(
            a.url,
            json.dumps({"text": random.choice(TICKETS)}).encode(),
            {"Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(req, timeout=5) as r:
                counts[str(r.status)] += 1
        except urllib.error.HTTPError as e:
            counts[str(e.code)] += 1
        except OSError:
            counts["no response"] += 1
        time.sleep(1 / a.rps)
except KeyboardInterrupt:
    pass
print(dict(counts))
