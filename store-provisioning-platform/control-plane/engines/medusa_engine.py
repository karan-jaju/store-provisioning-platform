"""Medusa engine stub for Round 1; provision raises by design."""

from engines.base import BaseEngine

class MedusaEngine(BaseEngine):

    def provision(self, store_id: str) -> str:
        """Medusa provisioning is not implemented in Round 1."""
        raise Exception("Medusa provisioning not implemented.")

    def delete(self, store_id: str):
        """
        Safe delete.

        Since provisioning never happened,
        deletion should behave as already deleted.
        """
        return