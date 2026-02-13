"""WooCommerce engine backed by Bitnami WordPress chart and a golden image."""

from engines.base import BaseEngine
from provisioner.create_store import provision_store
from provisioner.delete_store import delete_store

class WooEngine(BaseEngine):
    """
    WooCommerce engine implementation.
    Uses WordPress + MariaDB Helm stack.
    """

    def provision(self, store_id: str) -> str:
        """Provision a WooCommerce store and return its storefront URL."""
        return provision_store(store_id)

    def delete(self, store_id: str):
        """Delete a WooCommerce store; treat missing resources as deleted."""
        try:
            delete_store(store_id)

        except Exception as e:

            msg = str(e).lower()

            safe_patterns = [
                "not found",
                "does not exist",
                "release: not found",
                "namespace not found",
                "unknown resource"
            ]

            if any(p in msg for p in safe_patterns):
                return

            raise