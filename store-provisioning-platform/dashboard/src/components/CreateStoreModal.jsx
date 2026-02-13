// Engine picker and "Create Store" action launcher.
import { useState } from "react";

export default function CreateStoreModal({ onCreate }) {
  const [engine, setEngine] = useState("woocommerce");

  return (
    <div className="bg-card p-4 rounded-xl border border-border flex gap-3">
      <select
        value={engine}
        onChange={(e) => setEngine(e.target.value)}
        className="bg-bg border border-border px-3 py-2 rounded-lg"
      >
        <option value="woocommerce">WooCommerce</option>
        <option value="medusa">Medusa (stub)</option>
      </select>

      <button
        onClick={() => onCreate(engine)}
        className="bg-primary px-4 py-2 rounded-lg hover:opacity-90"
      >
        Create Store
      </button>
    </div>
  );
}
