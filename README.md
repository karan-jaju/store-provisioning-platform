# Store Platform

Multi-tenant eCommerce provisioning platform built with:

- Kubernetes
- Helm
- WordPress + WooCommerce Golden Image
- FastAPI Control Plane
- React Dashboard

## Architecture

Control Plane → Provisions isolated store namespaces  
Golden Image → Preconfigured WooCommerce  
Helm → Deploys platform components  

## Deployment

Local:

```bash
helm install store-platform ./helm/store-platform \
-n control-plane \
--create-namespace \
-f values-local.yaml
```

Production:

```bash
helm install store-platform ./helm/store-platform \
-n control-plane \
--create-namespace \
-f values-prod.yaml
```