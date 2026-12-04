# SweetCrust on Amazon EKS

> EKS, EC2 worker nodes, ECR, LoadBalancer services and persistent EBS volumes can incur AWS charges. Delete the lab cluster when finished.

## 1. Prerequisites

Install and configure AWS CLI v2, kubectl, eksctl, Helm and Docker. Configure credentials with an IAM identity allowed to create EKS, EC2, IAM, ECR and related networking resources. Never put AWS keys in Git.

```bash
aws sts get-caller-identity
aws configure                 # Only if credentials are not already configured.
eksctl version
kubectl version --client
helm version
```

## 2. Create the EKS cluster

Run from the project root:

```bash
eksctl create cluster -f eks/eksctl-cluster.yaml
aws eks update-kubeconfig --region ap-south-1 --name sweetcrust-eks
kubectl get nodes -o wide
```

## 3. Build and push images to ECR

Replace `<ACCOUNT_ID>` and region as appropriate. Create one repository per image.

```bash
export AWS_REGION=ap-south-1
export ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
export REGISTRY="$ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com"

aws ecr create-repository --repository-name sweetcrust-frontend || true
aws ecr create-repository --repository-name sweetcrust-backend || true
aws ecr get-login-password --region "$AWS_REGION" | docker login --username AWS --password-stdin "$REGISTRY"

docker build -t sweetcrust-frontend:1.0.0 ./frontend
docker build -t sweetcrust-backend:1.0.0 ./backend

docker tag sweetcrust-frontend:1.0.0 "$REGISTRY/sweetcrust-frontend:1.0.0"
docker tag sweetcrust-backend:1.0.0 "$REGISTRY/sweetcrust-backend:1.0.0"
docker push "$REGISTRY/sweetcrust-frontend:1.0.0"
docker push "$REGISTRY/sweetcrust-backend:1.0.0"
```

## 4. Deploy with Helm

```bash
helm upgrade --install sweetcrust helm/sweetcrust \
  --namespace bakery-dev --create-namespace \
  -f environments/dev/values.yaml \
  --set frontend.image.repository="$REGISTRY/sweetcrust-frontend" \
  --set backend.image.repository="$REGISTRY/sweetcrust-backend" \
  --set frontend.image.pullPolicy=IfNotPresent \
  --set backend.image.pullPolicy=IfNotPresent

kubectl get pods,svc,pvc -n bakery-dev
```

For EKS, set the frontend Service to `LoadBalancer` in an EKS-specific values file, or install an Ingress controller and configure Ingress. Do not expose MySQL publicly. Replace demo passwords with Kubernetes Secrets or an external secret manager before any shared environment.

## 5. Install ingress-nginx (optional, used by canary/A-B/shadow labs)

```bash
helm upgrade --install ingress-nginx ingress-nginx \
  --repo https://kubernetes.github.io/ingress-nginx \
  --namespace ingress-nginx --create-namespace \
  --set controller.service.type=LoadBalancer
kubectl get svc -n ingress-nginx -w
```

Wait for the external address, then create DNS pointing your test hostname to it. For AWS production, evaluate AWS Load Balancer Controller / ALB and its traffic-routing capabilities too.

## 6. Deploy strategy labs

The strategy manifests use namespace `bakery-strategy`. First create it, then ensure the images referenced in manifests exist in ECR and update the image names in the YAML files to `$REGISTRY/...` (or maintain a private registry pull configuration).

```bash
kubectl create namespace bakery-strategy
kubectl apply -f deployment-strategies/blue-green/deployments.yaml
kubectl apply -f deployment-strategies/canary/ingress.yaml
```

Use `kubectl patch service bakery-live ...` as documented in the root README to switch blue/green. Canary, A/B and shadow examples require ingress-nginx and a DNS hostname routed to its LoadBalancer.

## 7. ArgoCD

Install ArgoCD using its official installation manifest, push this repository to GitHub, update `YOUR_GITHUB_USER` in `argocd/` and `argocd/strategies/`, then apply the desired Application YAML. ArgoCD must be able to pull the repository and the image pull identity must be able to read ECR. Configure ECR image pull credentials/IRSA or an appropriate credential automation approach; a GitOps controller does not automatically grant image-registry access.

## 8. Cleanup

```bash
eksctl delete cluster --name sweetcrust-eks --region ap-south-1
```

Deleting EKS does not necessarily delete every separately created ECR repository/image. Review and remove those resources if no longer needed.
