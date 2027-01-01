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

## 4. Node failure

Drill 3 is a planned move. This one is a node dying with no warning.

Find the node running Prometheus, so you can stop the other worker:

    kubectl get pods -A -o wide | grep -Ei 'prometheus|grafana'

Start a test app, and check that it has pods on both workers:

    kubectl create deployment web --image=nginx --replicas=6
    kubectl get pods -o wide

Break it:

    docker stop gpu-lab-worker2

Expect `NotReady` in under a minute, then about 5 minutes before the pods are
replaced. Work out what causes each wait.

Save the times before you restart the node:

    docker inspect -f '{{.State.FinishedAt}}' gpu-lab-worker2
    kubectl describe node gpu-lab-worker2 | grep -A8 Conditions
    kubectl get pods -o custom-columns=NAME:.metadata.name,NODE:.spec.nodeName,CREATED:.metadata.creationTimestamp

Recover and clean up:

    docker start gpu-lab-worker2
    kubectl delete deployment web
