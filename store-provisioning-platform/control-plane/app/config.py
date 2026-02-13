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

ENGINES = ["woocommerce", "medusa"]

ACTOR_USER = "USER"
ACTOR_SYSTEM = "SYSTEM"

DB_PATH = os.getenv("DB_PATH", "/data/store.db")

MAX_STORES = int(os.getenv("MAX_STORES", 7))

STORE_TIMEOUT = int(os.getenv("STORE_TIMEOUT", 1800))
DELETE_TIMEOUT = int(os.getenv("DELETE_TIMEOUT", 300))
CHECK_INTERVAL = int(os.getenv("CHECK_INTERVAL", 5))

RATE_LIMIT_CREATE = os.getenv("RATE_LIMIT_CREATE", "10/minute")

WORDPRESS_IMAGE = os.getenv("WORDPRESS_IMAGE")
WORDPRESS_TAG = os.getenv("WORDPRESS_TAG")

WORDPRESS_STORAGE = os.getenv("WORDPRESS_STORAGE", "5Gi")
WORDPRESS_DB_SIZE = os.getenv("WORDPRESS_DB_SIZE", "5Gi")

INGRESS_DOMAIN = os.getenv("INGRESS_DOMAIN", "localtest.me")