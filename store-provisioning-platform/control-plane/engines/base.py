from abc import ABC, abstractmethod

class BaseEngine(ABC):
    """
    Base contract for all store engines.
    Every engine MUST implement these methods.
    """

    @abstractmethod
    def provision(self, store_id: str) -> str:
        """
        Should provision infra and return store URL.
        """
        pass

    @abstractmethod
    def delete(self, store_id: str):
        """
        Should delete all infra for the store.
        """
        pass