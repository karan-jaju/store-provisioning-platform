"""Configuration and environment variables for the control plane.

Values are read from environment with reasonable defaults for local use.
Helm values feed these environment variables in deployments.
"""

import os

STORE_STATUS = [
    "REQUESTED",
    "PROVISIONING",
    "READY",
    "FAILED",
    "DELETE_REQUESTED",
    "DELETING",
    "DELETED",
    "DELETE_FAILED"
]

ENGINES = ["woocommerce", "medusa"]  # Supported engines; Medusa is stubbed in Round 1

ACTOR_USER = "USER"
ACTOR_SYSTEM = "SYSTEM"

DB_PATH = os.getenv("DB_PATH", "/data/store.db")  # SQLite DB path (PVC mounted)

MAX_STORES = int(os.getenv("MAX_STORES", 7))  # Capacity guard for concurrent active stores

STORE_TIMEOUT = int(os.getenv("STORE_TIMEOUT", 1800))   # Seconds to wait for store readiness
DELETE_TIMEOUT = int(os.getenv("DELETE_TIMEOUT", 300))  # Seconds to wait for namespace deletion
CHECK_INTERVAL = int(os.getenv("CHECK_INTERVAL", 5))    # Poll interval for monitors

RATE_LIMIT_CREATE = os.getenv("RATE_LIMIT_CREATE", "10/minute")  # SlowAPI-compatible rate string

WORDPRESS_IMAGE = os.getenv("WORDPRESS_IMAGE")  # Golden image repository
WORDPRESS_TAG = os.getenv("WORDPRESS_TAG")      # Golden image tag

WORDPRESS_STORAGE = os.getenv("WORDPRESS_STORAGE", "5Gi")  # WP PVC size
WORDPRESS_DB_SIZE = os.getenv("WORDPRESS_DB_SIZE", "5Gi")  # DB PVC size

INGRESS_DOMAIN = os.getenv("INGRESS_DOMAIN", "localtest.me")  # Base domain for per-store hosts