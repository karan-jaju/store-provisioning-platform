"""Engine abstraction for provisioning and deletion backends."""

from abc import ABC, abstractmethod

class BaseEngine(ABC):
    """
    Base contract for all store engines.
    Every engine MUST implement these methods.
    """

    @abstractmethod
    def provision(self, store_id: str) -> str:
        """
        Provision all infra for a store and return the storefront URL.
        """
        pass

    @abstractmethod
    def delete(self, store_id: str):
        """
        Delete all infra for the store; must be safe to call repeatedly.
        """
        pass