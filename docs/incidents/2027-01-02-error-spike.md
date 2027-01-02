# Incident: error spike that health checks missed

**Phase:** 1 (local)  
**Type:** planned drill  
**Date:** January 2, 2027  
**Detected by:** `ModelApiHighErrorRate` alert  
**User impact:** 1,895 of 8,685 requests failed with a `500` (21.8% of the full 15-minute load test, about 30% while the fault was live)

## Summary

A bad setting made the app fail about 30% of its requests. Both pods still showed as running and ready, because the health checks never test the prediction endpoint. The error rate alert fired 1 minute 22 seconds after traffic started. Setting the value back to 0 fixed it, and the rollout finished 13 seconds later.

## Timeline (PST)

| Time | Event |
|---|---|
| 05:30:48 | Bad setting applied: `ERROR_RATE=0.3` |
| 05:31:24 | Load test starts, about 10 requests per second |
| 05:31:46 | Alert goes to pending |
| 05:32:46 | Alert fires after its 1-minute wait |
| 05:34:15 | Checked pods, health endpoints, and logs |
| 05:42:19 | Fix applied |
| 05:42:32 | Rollout finished |
| 05:43:46 | Alert last seen firing |
| 05:46:24 | Load test ends |
| 05:46:43 | Alert confirmed cleared |

The fault was left in place for about 11 minutes on purpose, to collect evidence. That is not a response time.

![Grafana during the incident: 30.2% error rate, with 2 available pods and 0 restarts](../images/error-spike-dashboard.png)

## Root cause

`ERROR_RATE=0.3` tells the app to fail 30% of prediction requests. It is a fault switch built into the app for drills. Prometheus measured a 30.3% error rate.

## How I found it

1. The `ModelApiHighErrorRate` alert fired.
2. `kubectl get pods` showed both pods `1/1 Running` with 0 restarts.
3. `/healthz` and `/readyz` both returned OK.
4. `kubectl logs` showed the failures on both pods:

```text
ERROR injected failure (ERROR_RATE=0.3)
```

![Prometheus alerts page: ModelApiHighErrorRate is firing](../images/error-spike-alert.png)

## Why the health checks missed it

`/healthz` and `/readyz` return OK whenever the app is up. They don't test `/predict`, which is where the failures were. Kubernetes uses those two checks, so it saw two healthy pods, kept sending them traffic, and let the bad rollout finish.

In the [bad release drill](2026-12-27-bad-release.md), the app crashed on startup, so the readiness check blocked the rollout. Here the app started normally, so nothing blocked it.

## Fix

```bash
kubectl -n model-api set env deployment/model-api ERROR_RATE=0
```

This matches the value in Git. The smoke test passed afterward. The load test got a response to every request, so replacing the pods did not drop any connections.

## Also found

Both pods were on `gpu-lab-worker2` during the incident, so losing that one node would have taken the app down. The spread rule uses `ScheduleAnyway`, which is a preference and not a guarantee. After the fix, the pods were on separate workers.

## What I'd change

- **Test real predictions after each release.** The smoke test sends only one, which would pass about 70% of the time with this fault. Sending 20 would almost always catch it.
- **Roll back on error rate.** A release should stop or undo itself when errors rise, because readiness checks can't see this kind of failure.
- **Keep the health checks simple.** Tying them to error rate could take every pod out of service at once. The alert is the right tool here.
- **Fix the pod spread.** During a rollout the scheduler also counts the outgoing pods, which is probably why both new ones landed together. Adding `matchLabelKeys: [pod-template-hash]` to the spread rule should fix that. Not tested yet.
- **Start traffic before the fault next time,** to record a clean baseline first.
