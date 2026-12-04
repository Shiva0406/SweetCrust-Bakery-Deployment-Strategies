#!/usr/bin/env bash
# Mirror production requests to Green; mirrored responses are not sent to users.
set -euo pipefail
kubectl apply -f deployment-strategies/blue-green/deployments.yaml
kubectl apply -f deployment-strategies/shadow/ingress.yaml
kubectl get ingress -n bakery-strategy
