#!/usr/bin/env bash
# Recreate causes downtime: watch old Pods terminate before new Pods start.
set -euo pipefail
kubectl apply -f deployment-strategies/recreate/deployment.yaml
kubectl rollout status deployment/sweetcrust-api -n bakery-strategy
kubectl get pods -n bakery-strategy -w
