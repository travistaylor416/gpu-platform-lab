# Incident: bad release caught before it reached users

**Phase:** 1 (local)  
**Type:** planned drill  
**Date:** December 27, 2026  
**Detected by:** `ModelApiCrashLooping` alert  
**User impact:** none. The app handled 2,301 requests during the incident and all succeeded

## Summary

A release with a bad `MODEL_PATH` made the new pod crash on startup. The two existing pods kept serving traffic. The alert fired in about 2 minutes 20 seconds, and rolling back took about 1 second.

## Timeline (PST)

| Time | Event |
|---|---|
| 13:48:00 | Bad release starts a new pod, which crashes |
| ~13:49:20 | Prometheus first sees the crash loop |
| ~13:50:20 | Alert fires after its 1-minute wait |
| ~13:57 to 14:01 | Load test runs against the app: 2,301 requests, all `200` |
| 14:04:36 | Rollback starts |
| 14:04:37 | Rollback finished and smoke test passed |

Times marked `~` come from Prometheus and are approximate. The request count is the app's own counter in Prometheus. The bad release was left in place for about 16 minutes on purpose, to collect evidence.

![Prometheus alerts page: only the crash loop alert is firing](../images/alert-firing.png)

## Root cause

`MODEL_PATH` pointed to a file that doesn't exist. The app checks for the file at startup and exits with code 1:

```text
CRITICAL startup failed: MODEL_PATH does not exist: /does/not/exist
```

## How I found it

1. `kubectl get pods` showed one new pod in `CrashLoopBackOff` next to two healthy pods.
2. `kubectl describe pod` showed exit code 1, so the app quit by itself. The readiness probe got `connection refused` because the app never opened its port.
3. `kubectl logs --previous` gave the exact error.
4. `kubectl set env --list` confirmed the bad setting.

![Expanded alert: it names the exact pod that is crashing](../images/alert-detail.png)

## Why users weren't affected

- The new pod never passed its readiness check, so Kubernetes never sent it traffic.
- `maxUnavailable: 0` stopped the rollout from removing an old pod before a new one was ready.

## Fix

```bash
kubectl -n model-api rollout undo deployment/model-api
kubectl apply -k k8s
```

The second command matters. A rollback changes the live cluster without using the files in Git, so applying the repo again makes the two match.

## What I'd change

- **Release through Git.** This change was made directly on the cluster, so nothing reviewed it.
- **Record why each release happened.** The rollout history showed `<none>` for the change cause.
- **Check the model path before release,** so CI catches a missing file first.
- **Timestamp the load test.** The script doesn't log start and end times, so I had to use Prometheus to prove which run overlapped the incident.
