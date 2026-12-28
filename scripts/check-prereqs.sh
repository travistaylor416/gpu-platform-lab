#!/usr/bin/env bash
# Checks that this machine can run the lab. Changes nothing.
set -uo pipefail
fail=0

for tool in docker kind kubectl helm python3 curl openssl; do
  if command -v "$tool" >/dev/null; then
    echo "ok       $tool"
  else
    echo "MISSING  $tool"
    fail=1
  fi
done

if docker info >/dev/null 2>&1; then
  echo "ok       Docker is running"
else
  echo "PROBLEM  Docker isn't running, or your user can't reach it"
  fail=1
fi

mem_gb=$(awk '/MemTotal/ {print int($2/1024/1024)}' /proc/meminfo)
echo "info     ${mem_gb} GB memory visible (8 GB or more recommended)"

# Skip the port check when our own cluster is the thing using the ports.
if ! kind get clusters 2>/dev/null | grep -qx gpu-lab; then
  for port in 8080 3000 9090; do
    if (exec 3<>"/dev/tcp/127.0.0.1/$port") 2>/dev/null; then
      echo "PROBLEM  port $port is in use; stop that program or edit cluster/kind.yaml"
      fail=1
    else
      echo "ok       port $port is free"
    fi
  done
fi
exit $fail
