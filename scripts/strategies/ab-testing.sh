#!/usr/bin/env bash
# Route requests with X-Bakery-Variant: experiment to the Green variant.
set -euo pipefail
kubectl apply -f deployment-strategies/blue-green/deployments.yaml
kubectl apply -f deployment-strategies/ab-testing/ingress.yaml
kubectl get ingress -n bakery-strategy
