from engines.base import BaseEngine

class MedusaEngine(BaseEngine):

    def provision(self, store_id: str) -> str:
        raise Exception("Medusa provisioning not implemented.")

    def delete(self, store_id: str):
        """
        Safe delete.

        Since provisioning never happened,
        deletion should behave as already deleted.
        """
        return