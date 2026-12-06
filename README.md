# SweetCrust Bakery — Kubernetes + Helm + ArgoCD learning project

A classic bakery storefront (React/Vite), FastAPI API, and MySQL. Deployable to a Kind cluster on Linux EC2 with Helm; ArgoCD manages environment releases.

## Project tree 
```text
sweetcrust-bakery/
├── frontend/                 # React storefront, Nginx container
├── backend/                  # FastAPI, SQLAlchemy, MySQL, Prometheus metrics
├── helm/sweetcrust/          # reusable Helm chart
│   ├── templates/            # deployments, services, ingress, config, secrets, HPA, PVC
│   └── values.yaml
├── environments/             # dev/staging/prod values overlays
├── argocd/                   # ArgoCD Application manifests
├── k8s/                      # Kind cluster config and bootstrap manifests
└── scripts/                  # install/deploy/test helpers
```

## Quick start on Ubuntu EC2 (learning setup)
> Kind-in-EC2 needs Docker and sufficient resources. For browser access, expose NodePort through EC2 security group only to your IP. Do not expose MySQL publicly.

1. Install Docker, kubectl, Kind, Helm, and ArgoCD CLI (see official docs).
2. Create cluster: `kind create cluster --config k8s/kind-config.yaml --name sweetcrust`
3. Build/load images:
   ```bash
   docker build -t sweetcrust-backend:1.0.0 backend
   docker build -t sweetcrust-frontend:1.0.0 frontend
   kind load docker-image sweetcrust-backend:1.0.0 --name sweetcrust
   kind load docker-image sweetcrust-frontend:1.0.0 --name sweetcrust
   ```
4. Install chart directly for first learning pass:
   `helm upgrade --install sweetcrust helm/sweetcrust -n bakery-dev --create-namespace -f environments/dev/values.yaml`
5. Install ArgoCD in cluster:
   `kubectl create namespace argocd` then apply the official ArgoCD install manifest. For a local lab, follow https://argo-cd.readthedocs.io/en/stable/getting_started/ .
6. Apply the Application: `kubectl apply -f argocd/dev.yaml`. Change `repoURL` and `targetRevision` to your Git repository branch. Chart path is `helm/sweetcrust`; values file is `environments/dev/values.yaml`.
7. Access storefront using NodePort 30080 (EC2 security group allowlist your IP; on Kind ensure port mapping as configured below). For the EC2 host port, configure Kind port mapping and/or use `kubectl port-forward svc/sweetcrust-frontend 8080:80 -n bakery-dev`.

## Environments
- Dev: 1 replica, lower resources, local image pull policy.
- Staging: 2 replicas and modest resource requests.
- Prod: 3 replicas, resource limits and HPA. In a real production environment use managed MySQL, TLS ingress, external secret management, backups, and a multi-node cluster. Kind on one EC2 instance is a lab, not production HA.

## API endpoints
- `GET /api/health` and `/api/ready`
- `GET /api/products`, `GET /api/products/{id}`
- `POST /api/auth/register` (demo registration)
- `POST /api/orders` and `GET /api/orders?email=...`
- `POST /api/reviews`
- `GET /metrics`

## Important learning notes
This is a practice baseline. Password hashing, authentication tokens, admin authorization, input hardening, payment integrations, rate limiting, secret rotation, and backup/restore should be completed before internet-facing production use. Chart Secrets are Kubernetes Secret objects but values files are not encrypted; use External Secrets / SOPS in production. MySQL PVC data persistence depends on Kind node storage.

## Deployment strategy practice

See [README-DEPLOYMENT-STRATEGIES.md](README-DEPLOYMENT-STRATEGIES.md) for commented Kubernetes manifests and hands-on execution steps for RollingUpdate, Recreate, Blue-Green, Canary, A/B and Shadow releases on Kind and Amazon EKS. The EKS-specific cluster and ECR instructions are in `eks/README.md`.
