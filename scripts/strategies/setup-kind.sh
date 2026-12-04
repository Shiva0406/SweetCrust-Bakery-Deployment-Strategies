#!/usr/bin/env bash
# Create the practice namespace and load the local application images into Kind.
set -euo pipefail
kind get clusters | grep -q '^sweetcrust$' || kind create cluster --config k8s/kind-config.yaml --name sweetcrust
kubectl create namespace bakery-strategy --dry-run=client -o yaml | kubectl apply -f -
# Build/load images from the project root. The tags must match the strategy manifests.
docker build -t sweetcrust-frontend:1.0.0 ./frontend
docker build -t sweetcrust-backend:1.0.0 ./backend
# For the lab, tag the same build as v2 so the sample manifests can start.
# Replace this with a genuinely changed v2 build when practicing real releases.
docker tag sweetcrust-frontend:1.0.0 sweetcrust-frontend:2.0.0
kind load docker-image sweetcrust-frontend:1.0.0 --name sweetcrust
kind load docker-image sweetcrust-frontend:2.0.0 --name sweetcrust
kind load docker-image sweetcrust-backend:1.0.0 --name sweetcrust
