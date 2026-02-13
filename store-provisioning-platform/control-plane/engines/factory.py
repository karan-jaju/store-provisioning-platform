"""Factory to resolve a concrete engine implementation by name."""

from engines.woo_engine import WooEngine
from engines.medusa_engine import MedusaEngine

def get_engine(engine_name: str):
    """Return an engine instance for a supported `engine_name`.

    Raises:
        ValueError: if the engine name is not supported.
    """

    engines = {
        "woocommerce": WooEngine(),
        "medusa": MedusaEngine(),
    }

    engine = engines.get(engine_name)

    if not engine:
        raise ValueError(f"Unsupported engine: {engine_name}")

    return engine