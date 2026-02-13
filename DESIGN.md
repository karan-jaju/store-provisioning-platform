# Store Provisioning Platform — Design & Tradeoffs

This document describes the system design, components, flows, isolation and security posture, scaling plan, observability, and the local→prod deployment story for the Kubernetes-based store provisioning platform.

## Goals

- Provision isolated, functioning e-commerce stores on Kubernetes
- Support multiple engines (WooCommerce implemented; Medusa stubbed)
- Kubernetes-native orchestration with Helm, Deployments, Services, Ingress, PVCs
- Namespace-per-store isolation and persistent storage
- Same Helm charts for local and prod with value overrides only

## High-Level Architecture

- Control Plane (FastAPI):
  - REST API for stores, events, and metrics
  - Orchestrates provisioning/deletion in background threads
  - Uses Helm and kubectl from inside the pod to manage per-store releases
  - Persists state in SQLite (PVC-backed)
- Engines:
  - `WooEngine`: provisions Bitnami WordPress chart with a golden Woo image
  - `MedusaEngine`: stubbed (delete is a no-op; provision raises)
- Provisioner:
  - Kubernetes helpers to create namespace, apply ResourceQuota/LimitRange
  - Helm install/uninstall of per-store releases
  - Readiness wait with timeout, safe cleanup on failure
- Dashboard (React):
  - Lists stores & health; create/delete/purge; view events; simple metrics
- Helm Chart (platform):
  - Deploys control plane + dashboard + PVC + RBAC + Ingress

### Component Diagram

```mermaid
flowchart LR
  U[User] --> UI[React Dashboard]
  UI --> API[FastAPI Control Plane]
  API --> DB[(SQLite on PVC)]
  API --> W[Provisioning Threads]
  W --> E1[Woo Engine]
  W --> E2[Medusa Engine (stub)]
  E1 --> K[Helm + Kubernetes API]
  K -->|create| NS[Namespace per Store]
  NS --> WP[WordPress+Woo (Bitnami)]
  NS --> M[(MariaDB PVC)]
  NS --> ING[Store Ingress]
  ING -->|store-*.domain| U
```

## Data Model

SQLite DB (PVC-backed) initialized at startup:

- `stores(store_id, engine, status, health_status, url, created_at)`
- `store_events(store_id, actor, event, message, timestamp)`

Events capture full lifecycle transitions and messages for user/system actions.

## API Surface (FastAPI)

- `GET /stores`: list stores
- `GET /stores/{id}`: get store
- `GET /stores/{id}/events`: list store events
- `POST /stores?engine=woocommerce|medusa`: create store (rate-limited)
- `DELETE /stores/{id}`: delete store infra (idempotent/safe retry)
- `DELETE /stores/{id}/purge`: remove store metadata (after `DELETED`)
- `GET /metrics`: counts for `total`, `ready`, `failed`, `provisioning`

Rate limiting via SlowAPI: global default `60/min` and create endpoint limit (e.g., `10/min`, override via values).

## Orchestration Flow

Create:
1) `POST /stores?engine=...`
2) Validate engine + capacity guard (`MAX_STORES`)
3) Create DB record (status `REQUESTED`) + log event
4) Spawn background thread: `PROVISIONING`
5) Engine resolves implementation; Woo paths:
   - Create namespace `<store-id>`
   - Apply `ResourceQuota` and `LimitRange`
   - `helm install <store-id> bitnami/wordpress` with:
     - Golden image: `karanj09/woo-store:15.0`
     - Ingress host: `<store-id>.${INGRESS_DOMAIN}`
     - Per-release DB (MariaDB) with PVCs
   - Wait for pods to be Ready (bounded by `STORE_TIMEOUT`)
6) On success: set status `READY`, store URL, log event
7) On failure: uninstall release + delete namespace; set `FAILED`, log event

Delete:
1) `DELETE /stores/{id}` starts background deletion (`DELETING`)
2) `helm uninstall` + delete namespace; wait for namespace disappearance (bounded by `DELETE_TIMEOUT`)
3) On success: status `DELETED`; on failure: `DELETE_FAILED` (UI surfaces retry)

Health Monitoring:
- Background thread periodically checks pod readiness in `READY` namespaces and updates `health_status` to `HEALTHY`/`UNHEALTHY`

### Provisioning Sequence

```mermaid
sequenceDiagram
  participant U as User
  participant UI as Dashboard
  participant API as Control Plane (FastAPI)
  participant DB as SQLite (PVC)
  participant W as Worker Thread
  participant E as Woo Engine
  participant K as Kubernetes/Helm
  participant S as Store Namespace

  U->>UI: Click Create Store
  UI->>API: POST /stores?engine=woocommerce
  API->>DB: Insert store REQUESTED + event
  API-->>UI: 200 store_id
  API->>W: start_provisioning(store_id)
  W->>E: provision(store_id)
  E->>K: create namespace, quotas/limits
  E->>K: helm install bitnami/wordpress
  K-->>E: pods ready
  E-->>W: return store URL
  W->>DB: Update status READY, url
  UI->>API: GET /stores (poll)
  API->>DB: Health monitor writes HEALTHY/UNHEALTHY
  UI-->>U: Show READY + Visit URL
```

## Kubernetes Resources (Per Store)

- Namespace: `<store-id>`
- ResourceQuota: caps CPU/memory, PVCs, pods, services
- LimitRange: default requests/limits and min/max per container
- Bitnami WordPress chart release:
  - Deployment/StatefulSet + Services + Secrets + PVCs
  - Ingress for `http://<store-id>.<domain>`

Platform Namespace (`control-plane`):
- Deployment for control plane (with Service, Ingress)
- Deployment for dashboard (with Service, Ingress)
- PVC for control plane SQLite database
- RBAC: ServiceAccount + ClusterRole + ClusterRoleBinding for provisioning

## Isolation & Persistence

- Namespace-per-store provides blast-radius isolation for workloads, secrets, and PVCs
- WordPress and MariaDB each receive their own PVCs; data persists across restarts
- Control-plane DB is persisted in its own PVC

## Security Posture

- Secrets: database credentials passed to chart via Helm values; no hardcoded secrets in code
- RBAC: control-plane ServiceAccount bound to a ClusterRole with the verbs and resources required to provision namespaces, RBAC, workloads, PVCs, and ingress
- Ingress: Traefik assumed; TLS can be added with cert-manager annotations (see below)
- Containers: base images (python:3.11-slim, nginx:alpine, bitnami/wordpress); future work to enforce `runAsNonRoot`, drop capabilities, and use read-only root FS for control-plane/dashboard

TLS (optional):
- Install cert-manager; add annotations and TLS blocks to the platform ingresses; for per-store ingresses, extend the engine to set TLS hosts and reference `ClusterIssuer`

## Guardrails & Abuse Prevention

- Rate limiting: create endpoint limited (e.g., `3/min` locally)
- Capacity guard: `MAX_STORES` at control plane level
- Kubernetes-level: per-namespace `ResourceQuota` and `LimitRange`
- Deletion: safe re-tries; purge requires explicit action after `DELETED`
- Future: per-user quotas, API auth, audit actor identity propagation

## Idempotency & Failure Handling

- Namespace creation is idempotent (existence check)
- Helm install wrapped with cleanup on failure (uninstall + namespace delete)
- Deletion treats missing resources as already-deleted (safe patterns)
- Timeouts: `STORE_TIMEOUT` and `DELETE_TIMEOUT` ensure bounded waits
- Events log all transitions for post-mortem analysis

## Observability

- Store-level events (actor, event, message, timestamp) visible in dashboard and Simple metrics endpoint `/metrics` for counts
- Future: provisioning duration histograms, structured logs, Prometheus metrics

## Local → Prod Story (Helm Values)

- `values-local.yaml` vs `values-prod.yaml` change:
  - Ingress hosts (`api.*`, `dashboard.*`)
  - Resource limits, `MAX_STORES`, rate limits
  - Storage class and PVC sizes
  - Image repositories/tags
- Domains:
  - Local: `*.localtest.me` resolves to `127.0.0.1`; port `8080` mapped to cluster LB :80 (k3d flags)
  - Prod: real DNS; optionally enable TLS

## Upgrade & Rollback

- Platform: standard Helm `upgrade`/`rollback` for control plane and dashboard
- Stores: governed by engine; extend engine to track and mutate per-release chart/image versions, with safe rollback (Helm history per release)

## Security Hardening (Next Steps)

- Narrow ClusterRole to least privilege (drop unneeded verbs/resources)
- Add NetworkPolicies per store namespace (deny-by-default; allow WordPress↔MariaDB and Ingress↔WP)
- Run control plane and dashboard as non-root with securityContext
- Generate random admin/password per store and surface via dashboard (download-once Secret)
- Add API auth and per-user quotas (rate limits, max stores)

## Known Gaps (Round 1)

- Medusa engine is stubbed (provisioning not implemented)
- No TLS by default; cert-manager integration is not yet wired
- SQLite limits platform HA; single-replica control plane
- Upgrade path for per-store releases not yet surfaced in API/UI

## Golden Image Details

- Image: `karanj09/woo-store:15.0` (based on `bitnami/wordpress`)
- Init script:
  - Installs WooCommerce + Storefront theme
  - Configures permalinks and hides onboarding
  - Enables COD payment method
  - Seeds 4 demo products with images
  - Idempotent (lock file) and waits for core install + tables

## File Map

- Control plane: `store-provisioning-platform/control-plane/app`
- Engines: `store-provisioning-platform/control-plane/engines`
- Provisioner: `store-provisioning-platform/control-plane/provisioner`
- Dashboard: `store-provisioning-platform/dashboard`
- Helm chart: `store-provisioning-platform/helm/store-platform`
- Golden image: `store-provisioning-platform/woo-image`
