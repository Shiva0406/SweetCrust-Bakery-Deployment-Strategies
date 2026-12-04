#!/usr/bin/env bash
# Deploy dev directly with Helm (useful before connecting ArgoCD).
set -euo pipefail
helm upgrade --install sweetcrust helm/sweetcrust --namespace bakery-dev --create-namespace -f environments/dev/values.yaml
kubectl rollout status deployment/sweetcrust-backend -n bakery-dev
kubectl rollout status deployment/sweetcrust-frontend -n bakery-dev
