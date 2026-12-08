# SweetCrust Bakery — Deployment Strategies Lab

This extension adds practical Kubernetes release strategies for Kind on EC2 Linux and Amazon EKS. Read this file together with `README.md`, `deployment-strategies/README.md` and `eks/README.md`.

## A. Understand the difference

An environment describes *where/how* the application runs (dev, staging, prod): replica counts, resource limits, storage, secrets and hostnames.
A deployment strategy describes *how a new version replaces or coexists with the old version* (RollingUpdate, Recreate, Blue-Green, Canary, A/B, Shadow).
They are independent dimensions. For example, staging can use Canary while dev uses RollingUpdate.

## B. Strategy comparison

| Strategy | How it works | Downtime | Main Kubernetes building block |
|---|---|---:|---|
| Rolling Update | Gradually replace old Pods with new Pods | Usually none, if readiness/capacity are correct | Deployment `strategy.rollingUpdate` |
| Recreate | Terminate all old Pods, then create new Pods | Yes | Deployment `strategy.type: Recreate` |
| Blue-Green | Run both versions; switch Service selector | Usually none | Two Deployments + Service selector |
| Canary | Send a small share of traffic to the new version | Usually none | Ingress/controller traffic weighting |
| A/B | Route selected users/requests to a variant | Usually none | Ingress header/cookie routing |
| Shadow | Duplicate requests to a candidate; ignore its response | No customer-facing switch | Ingress/service-mesh traffic mirroring |

## C. Kind on EC2 Linux — setup

### 1. Install tools

Install Docker, kubectl, Kind and Helm using their official installation guides. Then:

```bash
sudo systemctl enable --now docker
sudo usermod -aG docker "$USER"
newgrp docker
docker version
kubectl version --client
kind version
helm version
```

### 2. Create cluster and load images 

Run from the repository root:

```bash
kind create cluster --config k8s/kind-config.yaml --name sweetcrust
chmod +x scripts/strategies/*.sh
./scripts/strategies/setup-kind.sh
kubectl get nodes
kubectl get pods -A
```

If the cluster already exists, the setup script reuses it and loads the local images. `imagePullPolicy: IfNotPresent` lets the nodes use the loaded images.

### 3. Practice Rolling Update

```bash
kubectl apply -f deployment-strategies/rolling/deployment.yaml
kubectl rollout status deployment/sweetcrust-api -n bakery-strategy
kubectl get pods -n bakery-strategy -w
kubectl describe deployment sweetcrust-api -n bakery-strategy
```

Build a genuinely new image tag before changing the deployment image, e.g. `sweetcrust-backend:1.0.1`, load it with `kind load docker-image ... --name sweetcrust`, then:

```bash
kubectl set image deployment/sweetcrust-api api=sweetcrust-backend:1.0.1 -n bakery-strategy
kubectl rollout status deployment/sweetcrust-api -n bakery-strategy
kubectl rollout history deployment/sweetcrust-api -n bakery-strategy
kubectl rollout undo deployment/sweetcrust-api -n bakery-strategy
```

Observe `maxSurge: 1` and `maxUnavailable: 0`: Kubernetes may temporarily create one extra Pod, and should not intentionally reduce the desired available count during a healthy rollout. Readiness failures or insufficient cluster capacity can still stall a rollout.

### 4. Practice Recreate

```bash
kubectl apply -f deployment-strategies/recreate/deployment.yaml
kubectl get pods -n bakery-strategy -w
```

For a clearer experiment, change the image to a new tag and apply again. Observe old Pods terminate before new Pods become ready. This strategy is useful only when simultaneous versions cannot safely coexist.

### 5. Practice Blue-Green

```bash
kubectl apply -f deployment-strategies/blue-green/deployments.yaml
kubectl rollout status deployment/bakery-blue -n bakery-strategy
kubectl rollout status deployment/bakery-green -n bakery-strategy
kubectl get endpoints bakery-live -n bakery-strategy
```

The live Service initially selects `track: blue`. The setup script tags the same frontend build as `2.0.0` only to make the candidate manifest runnable; replace it with a genuinely different build for meaningful release testing. Test Green privately with:

```bash
kubectl port-forward svc/bakery-green-test 8085:80 -n bakery-strategy
```

Open `http://localhost:8085` (or use an SSH tunnel if Kind runs on EC2). Switch live traffic to Green:

```bash
kubectl patch service bakery-live -n bakery-strategy --type=merge -p '{"spec":{"selector":{"app":"bakery-web","track":"green"}}}'
kubectl get endpoints bakery-live -n bakery-strategy
```

Rollback to Blue:

```bash
kubectl patch service bakery-live -n bakery-strategy --type=merge -p '{"spec":{"selector":{"app":"bakery-web","track":"blue"}}}'
```

### 6. Install ingress-nginx for Canary, A/B and Shadow

These examples require ingress-nginx. Install the Kind-specific controller manifest:

```bash
kubectl apply -f https://raw.githubusercontent.com/kubernetes/ingress-nginx/controller-v1.12.1/deploy/static/provider/kind/deploy.yaml
kubectl wait --namespace ingress-nginx --for=condition=Ready pod --selector=app.kubernetes.io/component=controller --timeout=180s
```

For a lab on EC2, port-forward the controller and reach it from your laptop using an SSH tunnel:

```bash
kubectl port-forward -n ingress-nginx svc/ingress-nginx-controller 8088:80
```

From your laptop, run `ssh -L 8088:127.0.0.1:8088 <user>@<EC2_PUBLIC_IP>` and use `http://bakery.local:8088` after adding `127.0.0.1 bakery.local` to your laptop hosts file. Keep the port-forward process running.

Apply blue/green workloads first, then one routing lab at a time: 

```bash
kubectl apply -f deployment-strategies/blue-green/deployments.yaml
kubectl apply -f deployment-strategies/canary/ingress.yaml
kubectl get ingress -n bakery-strategy
```

Canary weight is initially 10%. Change `nginx.ingress.kubernetes.io/canary-weight` to 25, 50 and then 100, reapply and inspect metrics/logs between steps. Roll back by setting weight to 0 or deleting the canary Ingress.

For A/B, remove/replace the canary Ingress from the previous lab, then:

```bash
kubectl delete ingress bakery-canary -n bakery-strategy --ignore-not-found
kubectl apply -f deployment-strategies/ab-testing/ingress.yaml
curl -H 'Host: bakery.local' -H 'X-Bakery-Variant: experiment' http://127.0.0.1:8088/
curl -H 'Host: bakery.local' http://127.0.0.1:8088/
```

The experiment header selects the variant; ordinary requests remain on the stable service. In a real app, use controlled user cohorts/cookies and collect statistically meaningful results.

For Shadow, first remove the A/B canary Ingress, then:

```bash
kubectl delete ingress bakery-ab-test bakery-canary bakery-stable -n bakery-strategy --ignore-not-found
kubectl apply -f deployment-strategies/shadow/ingress.yaml
```

The mirror receives copies but does not send its response to the customer. Ensure the candidate is safe for duplicated requests: shadow traffic can trigger writes twice unless the candidate is isolated/read-only or side effects are disabled.

### 7. Practice Helm RollingUpdate and Recreate

The main Helm chart now exposes `frontend.strategy` and `backend.strategy`. Default is RollingUpdate. Run:

```bash
helm lint helm/sweetcrust
helm template bakery-dev helm/sweetcrust -n bakery-dev \
  -f environments/dev/values.yaml -f environments/strategies/rolling.yaml

helm upgrade --install bakery-dev helm/sweetcrust -n bakery-dev --create-namespace \
  -f environments/dev/values.yaml -f environments/strategies/rolling.yaml
```

For Recreate, use the second strategy values file:

```bash
helm upgrade --install bakery-dev helm/sweetcrust -n bakery-dev \
  -f environments/dev/values.yaml -f environments/strategies/recreate.yaml
```

Try environment + strategy combinations, for example staging + rolling:

```bash
helm upgrade --install bakery-staging helm/sweetcrust -n bakery-staging --create-namespace \
  -f environments/staging/values.yaml -f environments/strategies/rolling.yaml
```

Helm `-f` files are merged in order: later files override matching keys from earlier files. Thus environment settings remain, while strategy values override only the strategy keys.

## D. Amazon EKS

Follow `eks/README.md` for cluster creation, ECR image publishing, ingress-nginx and cleanup. Important differences from Kind:

1. Kind loads local images into its own nodes; EKS nodes cannot see your laptop/EC2 Docker images. Push images to ECR and reference ECR URIs.
2. EKS uses cloud networking and IAM; configure an image-pull identity/credentials for private ECR repositories.
3. For a public endpoint, use a LoadBalancer Service or an Ingress controller backed by a cloud load balancer. Do not expose MySQL publicly.
4. PersistentVolumeClaims need a compatible StorageClass/CSI driver. Confirm the EBS CSI driver and storage class before relying on persistent MySQL storage.
5. EKS costs money. Delete the cluster and review separately created ECR repositories/load balancers when done.

## E. ArgoCD GitOps practice

Install ArgoCD in the target cluster, push this repository to GitHub, replace `YOUR_GITHUB_USER` in the Application files, then apply only the selected strategy Application. Examples:

```bash
kubectl apply -f argocd/strategies/rolling/application.yaml
# Or choose ONE of:
# kubectl apply -f argocd/strategies/blue-green/application.yaml
# kubectl apply -f argocd/strategies/canary/application.yaml
# kubectl apply -f argocd/strategies/ab-testing/application.yaml
# kubectl apply -f argocd/strategies/shadow/application.yaml
```

Do not let ArgoCD and manual `kubectl` commands continuously manage the same resources at the same time. When using ArgoCD, commit desired state to Git and let ArgoCD reconcile it. For a blue/green traffic switch, change the Service selector in Git and sync; reverting that Git change is the GitOps rollback.

## F. Cleanup

```bash
kubectl delete namespace bakery-strategy --ignore-not-found
helm uninstall bakery-dev -n bakery-dev || true
kind delete cluster --name sweetcrust
```

For EKS, use `eksctl delete cluster --name sweetcrust-eks --region ap-south-1` after checking you no longer need the resources.

## G. Production engineering cautions

- Keep database schema changes backward-compatible across mixed versions (expand/contract migrations).
- Use immutable image tags or digests; avoid `latest` for controlled rollouts.
- Add readiness/liveness/startup probes, resource requests/limits, PodDisruptionBudgets and observability.
- Canary decisions should use error rate, latency and business metrics, not only Pod readiness.
- Shadow traffic may duplicate side effects; isolate writes and protect personal/customer data.
- A single Kind cluster on one EC2 host is a learning lab, not a highly available production platform.
- Use managed MySQL (such as RDS), backups, TLS, external secret management, private networking and tested disaster recovery for real production.
