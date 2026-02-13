from engines.woo_engine import WooEngine
from engines.medusa_engine import MedusaEngine

def get_engine(engine_name: str):

    engines = {
        "woocommerce": WooEngine(),
        "medusa": MedusaEngine(),
    }

    engine = engines.get(engine_name)

    if not engine:
        raise ValueError(f"Unsupported engine: {engine_name}")

    return engine