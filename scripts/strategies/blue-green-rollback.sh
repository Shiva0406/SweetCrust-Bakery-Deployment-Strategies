#!/usr/bin/env bash
# Instant traffic rollback to Blue; both deployments remain available.
set -euo pipefail
kubectl patch service bakery-live -n bakery-strategy --type=merge -p '{"spec":{"selector":{"app":"bakery-web","track":"blue"}}}'
kubectl get endpoints bakery-live -n bakery-strategy
