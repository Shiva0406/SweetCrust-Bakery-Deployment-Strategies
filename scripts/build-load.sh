#!/usr/bin/env bash
# Build app images locally and import them into the Kind cluster.
set -euo pipefail
CLUSTER="${CLUSTER:-sweetcrust}"
TAG="${TAG:-1.0.0}"
docker build -t sweetcrust-backend:"$TAG" backend
docker build -t sweetcrust-frontend:"$TAG" frontend
kind load docker-image sweetcrust-backend:"$TAG" --name "$CLUSTER"
kind load docker-image sweetcrust-frontend:"$TAG" --name "$CLUSTER"
