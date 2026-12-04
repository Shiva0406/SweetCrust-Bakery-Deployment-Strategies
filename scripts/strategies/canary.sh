#!/usr/bin/env bash
# Apply Blue/Green workloads first, then ingress-nginx canary routing.
set -euo pipefail
kubectl apply -f deployment-strategies/blue-green/deployments.yaml
kubectl apply -f deployment-strategies/canary/ingress.yaml
kubectl get ingress -n bakery-strategy
# Raise/lower canary percentage by editing canary-weight in ingress.yaml and reapplying.
