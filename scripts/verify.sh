#!/usr/bin/env bash
# Quick smoke checks for cluster resources and service endpoints.
set -euo pipefail
kubectl get pods,svc,pvc -n "${NAMESPACE:-bakery-dev}"
kubectl port-forward svc/sweetcrust-frontend 8080:80 -n "${NAMESPACE:-bakery-dev}"
