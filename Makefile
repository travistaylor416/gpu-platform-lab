CLUSTER := gpu-lab
IMAGE   := model-api:0.1.0
CHART_VERSION := 92.11.0
# Always name the context so these commands can't touch another cluster.
KUBECTL := kubectl --context kind-$(CLUSTER)
HELM    := helm --kube-context kind-$(CLUSTER)

.PHONY: help check test cluster monitoring deploy up smoke load grafana-password status down

help: ## Show these commands
	@grep -E '^[a-z-]+:.*##' $(MAKEFILE_LIST) | awk -F ':.*## ' '{printf "  make %-18s %s\n", $$1, $$2}'

check: ## Check tools, Docker, memory, and ports
	@./scripts/check-prereqs.sh

test: ## Run the app's unit tests
	python3 -m venv .venv
	.venv/bin/pip install -q -r app/requirements-dev.txt
	.venv/bin/pytest -q app/tests

cluster: ## Create the 3-node kind cluster
	@kind get clusters | grep -qx $(CLUSTER) || kind create cluster --name $(CLUSTER) --config cluster/kind.yaml --wait 120s

monitoring: ## Install Prometheus, Grafana, and Alertmanager
	@$(KUBECTL) get namespace monitoring >/dev/null 2>&1 || $(KUBECTL) create namespace monitoring
	@$(KUBECTL) -n monitoring get secret grafana-admin >/dev/null 2>&1 || \
	  $(KUBECTL) -n monitoring create secret generic grafana-admin \
	    --from-literal=admin-user=admin --from-literal=admin-password="$$(openssl rand -hex 12)"
	$(HELM) upgrade --install monitoring oci://ghcr.io/prometheus-community/charts/kube-prometheus-stack \
	  --version $(CHART_VERSION) --namespace monitoring --values monitoring/values.yaml --wait --timeout 10m
	$(KUBECTL) apply -k monitoring

deploy: ## Build the app and deploy it
	docker build -t $(IMAGE) app
	kind load docker-image $(IMAGE) --name $(CLUSTER)
	$(KUBECTL) apply -k k8s
	$(KUBECTL) -n model-api rollout status deployment/model-api --timeout=120s

up: check cluster monitoring deploy ## Build everything

smoke: ## Prove the app and monitoring work
	@./scripts/smoke-test.sh

load: ## Send 4 minutes of traffic
	@python3 scripts/load.py

grafana-password: ## Print the Grafana password (user: admin)
	@$(KUBECTL) -n monitoring get secret grafana-admin -o jsonpath='{.data.admin-password}' | base64 -d; echo

status: ## Show nodes and pods
	@$(KUBECTL) get nodes
	@$(KUBECTL) get pods -A -o wide

down: ## Delete the cluster and everything in it
	kind delete cluster --name $(CLUSTER)
