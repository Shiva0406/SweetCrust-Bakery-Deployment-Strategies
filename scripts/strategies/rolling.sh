#!/usr/bin/env bash
# Demonstrate RollingUpdate and inspect the rollout as it progresses.
set -euo pipefail
kubectl apply -f deployment-strategies/rolling/deployment.yaml
kubectl rollout status deployment/sweetcrust-api -n bakery-strategy
# Change the image tag to a tag you have built and loaded before running set image.
kubectl set image deployment/sweetcrust-api api=sweetcrust-backend:1.0.0 -n bakery-strategy
kubectl rollout status deployment/sweetcrust-api -n bakery-strategy
kubectl rollout history deployment/sweetcrust-api -n bakery-strategy
