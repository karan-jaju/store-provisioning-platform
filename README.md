# Store Provisioning Platform

Multi-tenant eCommerce provisioning platform that provisions isolated WooCommerce stores on Kubernetes using Helm, with a FastAPI control plane and a React dashboard. Architecture is designed to run locally (Kind/k3d/Minikube) and on a production-like VPS (k3s) by changing only Helm values.

- Kubernetes, Helm, Traefik ingress
- FastAPI Control Plane (provisioning orchestrator)
- React Dashboard (stores UI)
- Golden WooCommerce image (preconfigured WordPress + WooCommerce)
- Namespace-per-store isolation, PVC-backed persistence

See the detailed design at [DESIGN.md](DESIGN.md).

## Architecture Overview

```mermaid
flowchart LR
	U[User] --> UI[React Dashboard]
	UI --> API[FastAPI Control Plane]
	API --> DB[(SQLite PVC)]
	API --> W[Provisioning Threads]
	W --> E1[Woo Engine]
	E1 --> K[Helm + K8s]
	K -->|create| NS[Namespace per Store]
	NS --> WP[WordPress+Woo]
	NS --> M[(MariaDB PVC)]
	NS --> ING[Ingress]
	ING --> U
```

## Prerequisites

- Kubernetes cluster (recommended: k3d or k3s). For k3d, expose ports to host:
	- `-p "8080:80@loadbalancer" -p "8443:443@loadbalancer"`
- Ingress controller (Traefik is assumed; k3d/k3s include it by default). For Minikube, enable ingress addon and adapt values.
- Helm 3 installed
- A default dynamic storage class (e.g., `local-path` on k3d/k3s)
- Local domain resolution via `localtest.me` (built-in: any `*.localtest.me` resolves to `127.0.0.1`)

Example k3d cluster:

```bash
k3d cluster create store-platform \
	-p "8080:80@loadbalancer" \
	-p "8443:443@loadbalancer"
```

## Deploy (Local)

```bash
cd store-provisioning-platform
helm install store-platform ./helm/store-platform \
	-n control-plane \
	--create-namespace \
	-f helm/store-platform/values-local.yaml
```

Wait for pods and ingress:

```bash
kubectl get pods -n control-plane
kubectl get ingress -n control-plane
```

- Dashboard: http://dashboard.localtest.me:8080
- API: http://api.localtest.me:8080

## Deploy (VPS / k3s)

1) Point DNS records to your VPS (e.g., `api.example.com`, `dashboard.example.com`).
2) Edit [helm/store-platform/values-prod.yaml](store-provisioning-platform/helm/store-platform/values-prod.yaml) to set `controlPlane.ingress.host` and `dashboard.ingress.host` to your domains and adjust image tags/storageClass if needed.
3) Install with prod values:

```bash
cd store-provisioning-platform
helm install store-platform ./helm/store-platform \
	-n control-plane \
	--create-namespace \
	-f helm/store-platform/values-prod.yaml
```

Optional: Install cert-manager and enable TLS via Ingress annotations (documented in DESIGN.md under Security & TLS).

### AWS EC2 (k3s) Example

If you are deploying on AWS, the following recipe works well:

1) Launch an EC2 instance (Ubuntu 22.04 LTS recommended), at least `t3.medium` (2 vCPU / 4 GB). Attach a Security Group that allows inbound `22/tcp`, `80/tcp`, `443/tcp` from your IP or the internet (as appropriate).
2) SSH into the instance and install k3s (Traefik ingress and local-path storage are included by default):

```bash
curl -sfL https://get.k3s.io | sh -
sudo kubectl get nodes -o wide
```

3) Get the public IP (or allocate an Elastic IP) and set domains. Without DNS, you can use a wildcard resolver like `nip.io` or `sslip.io`:

```bash
EC2_IP=$(curl -s http://checkip.amazonaws.com)
echo "Public IP: $EC2_IP"
```

4) Update [values-prod.yaml](store-provisioning-platform/helm/store-platform/values-prod.yaml):
- `controlPlane.ingress.host: "api.${EC2_IP}.nip.io"`
- `dashboard.ingress.host: "dashboard.${EC2_IP}.nip.io"`
- Optionally set `controlPlane.persistence.storageClass` to your k3s default (usually `local-path`).
- For store URLs, use a domain that resolves to the EC2 IP (e.g., set `controlPlane.env.INGRESS_DOMAIN: "${EC2_IP}.nip.io"`). See DESIGN.md notes regarding store ingress domains.

5) Install the chart on the EC2 host:

```bash
cd store-provisioning-platform
helm install store-platform ./helm/store-platform \
	-n control-plane \
	--create-namespace \
	-f helm/store-platform/values-prod.yaml
```

6) Access the platform:
- Dashboard: `http://dashboard.${EC2_IP}.nip.io`
- API: `http://api.${EC2_IP}.nip.io`

Notes:
- If you own a domain, create A records for `api` and `dashboard` to the EC2 public IP and use those hosts in `values-prod.yaml` instead of `nip.io`.
- For TLS, install cert-manager on k3s and add TLS blocks/annotations to the ingresses. See DESIGN.md for guidance.

## Using the Platform

1) Open the dashboard: http://dashboard.localtest.me:8080
2) Click “Create Store”, choose engine:
	 - `WooCommerce` → fully implemented
	 - `Medusa` → stubbed (will error by design in Round 1)
3) The store appears with status transitions: REQUESTED → PROVISIONING → READY (or FAILED). Health turns to HEALTHY when pods are ready.
4) Click “Visit” to open the storefront (`http://<store-id>.localtest.me:8080`).

### Place an order (Definition of Done)

WooCommerce golden image is preloaded with demo products and COD checkout.

1) Visit store (Visit link in dashboard)
2) Add any product to cart
3) Checkout using Cash on Delivery (COD)
4) Confirm order appears in admin:
	 - Admin URL: append `/wp-admin`
	 - Credentials: `admin` / `admin123`

### Delete and Purge a Store

- Delete: from dashboard row action (or API `DELETE /stores/{id}`) → status becomes DELETING → DELETED
- Purge metadata: once status is DELETED, click the red trash action (or `DELETE /stores/{id}/purge`) to remove DB records and events

## API Quickstart

Base URL: `http://api.localtest.me:8080`

```bash
# List stores
curl -s http://api.localtest.me:8080/stores | jq

# Create Woo store
curl -s -X POST "http://api.localtest.me:8080/stores?engine=woocommerce" | jq

# Get events
curl -s http://api.localtest.me:8080/stores/<store-id>/events | jq

# Delete a store
curl -s -X DELETE http://api.localtest.me:8080/stores/<store-id>

# Purge metadata (after DELETED)
curl -s -X DELETE http://api.localtest.me:8080/stores/<store-id>/purge
```

## How It Works (High Level)

- Control Plane exposes APIs and writes to an internal SQLite DB (PVC-backed). It spawns background threads to provision/delete.
- WooCommerce engine installs Bitnami WordPress chart per-store using Helm inside the control-plane pod, in a dedicated namespace, with ResourceQuota and LimitRange applied.
- A Kubernetes health monitor updates store `health_status` based on pod readiness.
- Dashboard polls the API and provides create/delete/purge and events viewing.

Key implementation files:

- Control plane: [control-plane/app](store-provisioning-platform/control-plane/app)
- Woo engine: [control-plane/engines/woo_engine.py](store-provisioning-platform/control-plane/engines/woo_engine.py)
- Provisioner: [provisioner/create_store.py](store-provisioning-platform/control-plane/provisioner/create_store.py), [provisioner/delete_store.py](store-provisioning-platform/control-plane/provisioner/delete_store.py)
- Dashboard: [dashboard/src](store-provisioning-platform/dashboard/src)
- Helm chart: [helm/store-platform](store-provisioning-platform/helm/store-platform)
- Golden image: [woo-image](store-provisioning-platform/woo-image)

## Upgrades & Rollbacks

- Platform: use `helm upgrade --install` with updated image tags/values. Roll back with `helm rollback store-platform <REVISION>`.
- Stores: controlled by the engine (currently installs a fixed chart version and image). Future: promote versions via env in [config.py](store-provisioning-platform/control-plane/app/config.py) and reconcile running releases.