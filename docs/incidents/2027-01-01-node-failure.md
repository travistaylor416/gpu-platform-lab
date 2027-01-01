# Incident: worker node failure

**Phase:** 1 (local)  
**Type:** planned drill  
**Date:** January 1, 2027  
**Detected by:** hand, watching `kubectl get nodes`  
**User impact:** not measured. The drill used a throwaway nginx app with no traffic

## Summary

I stopped a worker node to see how long Kubernetes takes to replace the pods on it. With default settings it took 5 minutes 50 seconds. Shortening one timer cut that to 1 minute 18 seconds, with all 6 pods running 4 seconds later.

## Timeline (PST)

The test app was 6 nginx pods, with 3 on the node I stopped (`gpu-lab-worker2`).

| Event | Run 1: default (300 sec) | Run 2: 30 sec |
|---|---|---|
| Node stopped | 06:49:46 | 07:05:00 |
| Node marked `NotReady` | 06:50:37 | not captured |
| Replacement pods created | ~06:55:36 | 07:06:18 |
| All 6 pods running | not captured | 07:06:22 |
| **Node stopped to replacements created** | **5 min 50 sec** | **1 min 18 sec** |

The time marked `~` comes from pod age, so it could be off by a second or two. Each setting was tested once.

## Why it took that long

1. **Noticing took about 50 seconds.** The control plane waits for missed heartbeats before it marks a node `NotReady`.
2. **Then it waited 5 minutes.** Pods tolerate a `not-ready` or `unreachable` node for 300 seconds by default. Replacements are only created after that.

The 30-second setting shortens the second step, not the first. That's why recovery still took 78 seconds.

## What I noticed

- **Dead pods still showed `1/1 Running`.** Kubernetes shows the last status the node reported, so check the nodes as well as the pods.
- **Pods didn't rebalance.** After the node came back, all 6 stayed on the other worker.

## Fix

Add this to the pod template in the Deployment:

```yaml
tolerations:
  - {key: node.kubernetes.io/not-ready, operator: Exists, effect: NoExecute, tolerationSeconds: 30}
  - {key: node.kubernetes.io/unreachable, operator: Exists, effect: NoExecute, tolerationSeconds: 30}
```

This was tested on the nginx app only. It isn't in `k8s/deployment.yaml` yet.

**Tradeoff:** with a short timer, a brief network blip can move healthy pods. That's fine for small stateless apps, but risky for anything slow to start or holding data.

## What I'd change

- **Repeat it with traffic** against `model-api`, to count failed requests.
- **Check the alerting path.** Alertmanager runs as one pod, and it was on the node I stopped. I haven't confirmed whether notifications stop while that node is down.
- **Save timestamps before restarting the node.** I missed two of them.
