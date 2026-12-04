#!/usr/bin/env bash
# Deploy both colors, test Green, then switch the live Service selector.
set -euo pipefail
kubectl apply -f deployment-strategies/blue-green/deployments.yaml
kubectl rollout status deployment/bakery-blue -n bakery-strategy
kubectl rollout status deployment/bakery-green -n bakery-strategy
kubectl get endpoints bakery-live -n bakery-strategy
# Switch customer traffic to Green. Roll back by changing track=green to track=blue.
kubectl patch service bakery-live -n bakery-strategy --type=merge -p '{"spec":{"selector":{"app":"bakery-web","track":"green"}}}'
kubectl get endpoints bakery-live -n bakery-strategy
