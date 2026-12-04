# Deployment strategy lab

All examples are learning manifests in namespace `bakery-strategy`. The demo uses the project's frontend/backend image names and tags. For EKS, change image references to ECR URIs. The ingress examples require ingress-nginx.

- `rolling/`: one Deployment using `RollingUpdate`, `maxSurge`, `maxUnavailable`.
- `recreate/`: one Deployment using `Recreate`; observe downtime.
- `blue-green/`: Blue and Green Deployments plus a stable Service and a test Service.
- `canary/`: ingress-nginx canary weight annotation; requires a stable Ingress for the same host/path.
- `ab-testing/`: route requests with `X-Bakery-Variant: experiment` to the canary service.
- `shadow/`: mirror requests to the candidate; candidate responses are discarded.

Do not use the demo image tag as proof of a real version change: build distinct image tags for v1 and v2 and update the relevant manifest before a real rollout. Ensure application/database schema changes are backward-compatible during mixed-version rollouts.
