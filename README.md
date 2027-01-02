# GPU Platform Lab

An infrastructure project that builds, runs, monitors, and repairs a platform
for training and serving a small AI model.

**Status:** Phase 1 (local platform) in progress

## What runs today

```mermaid
flowchart LR
  L[Load script] --> A[Model API<br/>2 pods]
  subgraph kind[kind cluster: 1 control plane, 2 workers]
    A --> P[Prometheus]
    K[Cluster metrics] --> P
    P --> G[Grafana]
    P --> M[Alertmanager]
  end
```

The app sorts data center tickets into GPU, network, power, storage, cooling, or
other. It uses keyword rules for now. Phase 4 replaces them with a fine-tuned
model. All sample tickets are made up.

## Run it

You need Docker, kind, kubectl, Helm, Python 3, and make on Linux or WSL2.

```bash
make check    # confirm this machine is ready
make up       # build everything
make smoke    # prove it works
make load     # send traffic
make down     # delete it all
```

| Page | Address |
|---|---|
| App | http://localhost:8080/readyz |
| Grafana | http://localhost:3000 (user `admin`, password from `make grafana-password`) |
| Prometheus | http://localhost:9090 |

## Roadmap

| Phase | Goal | Adds | Status |
|---|---|---|---|
| 1. Local | App and monitoring on a laptop | `app/` `cluster/` `k8s/` `monitoring/` | In progress |
| 2. Cloud build | Repeatable cloud nodes | `terraform/` `ansible/` | Planned |
| 3. GPU practice | GPU scheduling and health checks | `slurm/`, DCGM | Planned |
| 4. Training | Fine-tune a small model on an H100 | `training/` | Planned |
| 5. Demo | Deploy the model, run drills, tear down | Evidence in `docs/` | Planned |

## Operations

- [Phase 1 results](docs/phase-1.md)
- [Incident drills](docs/drills.md)
- [Incident: bad release caught before it reached users](docs/incidents/2026-12-27-bad-release.md)
- [Incident: worker node failure, recovery cut from 5:50 to 1:18](docs/incidents/2027-01-01-node-failure.md)
- [Incident: error spike that health checks missed](docs/incidents/2027-01-02-error-spike.md)
- [Cost report](docs/cost-report.md)
