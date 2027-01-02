# Phase 1: local platform

The app and its monitoring run on a laptop in a 3-node kind cluster on WSL2.

## What's running

- **App:** two copies of a small API that sorts data center tickets (keyword rules for now)
- **Monitoring:** Prometheus, Grafana, and Alertmanager
- **Alerts:** app down, high error rate, slow responses, and crash loops

## Results

| Check | Result |
|---|---|
| Smoke test | Pass |
| Load tests, normal conditions | 2,274 of 2,274 and 2,300 of 2,300 requests succeeded |
| Load test, bad release live | 2,301 of 2,301 requests succeeded |
| Time to detect the bad release | About 2 minutes 20 seconds |
| Rollback and smoke test | About 1 second |
| Load test, error spike live for about 11 of 15 minutes | 1,895 of 8,685 requests failed |
| Time to detect the error spike | 1 minute 22 seconds after traffic started |

![Grafana dashboard after a load test: about 10 requests per second, no errors, and both pods available](images/dashboard-load-test.png)

![Smoke test passing and a load test with no failures. The password is blacked out.](images/smoke-test.png)

## Drills

| Drill | Status |
|---|---|
| 1. Bad release | [Done](incidents/2026-12-27-bad-release.md) |
| 2. Error spike | [Done](incidents/2027-01-02-error-spike.md) |
| 3. Node maintenance | Planned |
| 4. Node failure | [Done](incidents/2027-01-01-node-failure.md) |

## Lessons

- Work from the Linux home folder in WSL, not `/mnt/c`.
- After restarting a kind cluster, wait for the nodes to be `Ready` before testing.
- Passing health checks don't prove the app is working. Alert on failed requests too.
- After an emergency rollback, apply the files from Git again.
