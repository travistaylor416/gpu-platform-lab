# Incident drills

Run `make load` in a second terminal during each drill. Watch Grafana
(localhost:3000) and the Prometheus alerts page (localhost:9090/alerts).
Then write up what happened using `incidents/TEMPLATE.md`.

First, point kubectl at the lab: `kubectl config use-context kind-gpu-lab`

## 1. Bad release

Break it with a model path that doesn't exist:

    kubectl -n model-api set env deployment/model-api MODEL_PATH=/does/not/exist

Investigate:

    kubectl -n model-api get pods
    kubectl -n model-api logs <crashing-pod>
    kubectl -n model-api rollout status deployment/model-api --timeout=30s

Expect the new pod to crash while the two old pods keep serving. Work out why.

Recover:

    kubectl -n model-api rollout undo deployment/model-api

## 2. Error spike

Break it so 30% of requests fail:

    kubectl -n model-api set env deployment/model-api ERROR_RATE=0.3

Expect `ModelApiHighErrorRate` to fire within a few minutes. Every pod still
looks healthy, so work out why the health checks missed it.

Recover:

    kubectl -n model-api set env deployment/model-api ERROR_RATE=0

## 3. Node maintenance

Take a worker out of service:

    kubectl get nodes
    kubectl drain gpu-lab-worker --ignore-daemonsets --delete-emptydir-data

Expect the app pod to move to the other worker with few or no failed requests.
If Prometheus was on that node, its history resets. Work out how to prevent that.

Recover:

    kubectl uncordon gpu-lab-worker

Slurm has the same drain and resume idea, which you'll use in Phase 3.
