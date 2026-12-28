#!/usr/bin/env bash
# Proves the app answers and Prometheus is collecting its metrics.
set -euo pipefail

echo "1. App is ready"
curl -fsS --retry 10 --retry-delay 3 --retry-all-errors http://localhost:8080/readyz

echo "2. App classifies a ticket"
reply=$(curl -fsS http://localhost:8080/predict -H 'Content-Type: application/json' \
  -d '{"text":"GPU 3 reports Xid 79 and NVLink errors"}')
echo "$reply"
grep -Eq '"label": ?"gpu"' <<<"$reply"

echo "3. Prometheus sees both pods (can take 2 minutes)"
for _ in $(seq 1 40); do
  result=$(curl -fsS -G http://localhost:9090/api/v1/query \
    --data-urlencode 'query=sum(up{namespace="model-api"})' || true)
  if grep -q '"2"\]' <<<"$result"; then
    echo "PASS"
    exit 0
  fi
  sleep 5
done
echo "FAIL: Prometheus isn't scraping both pods. Look at http://localhost:9090/targets" >&2
exit 1
