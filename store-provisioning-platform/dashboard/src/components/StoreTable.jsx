// Table for listing stores with status, health and actions.
import StatusBadge from "./StatusBadge";
import { Trash2, Eye, RotateCcw } from "lucide-react";

// Minimal health indicator for READY stores based on control-plane updates.
function HealthBadge({ health }) {

  const colors = {
    HEALTHY: "text-green-400",
    UNHEALTHY: "text-red-400",
    UNKNOWN: "text-gray-400"
  };

  const icons = {
    HEALTHY: "🟢",
    UNHEALTHY: "🔴",
    UNKNOWN: "⚪"
  };

  return (
    <span className={colors[health]}>
      {icons[health] || "⚪"}
    </span>
  );
}


// Renders the store list; action handlers are passed from the page.
export default function StoreTable({
  stores,
  onDelete,
  onPurge,
  onRetry,
  onEvents
}) {

  return (
    <div className="bg-card p-6 rounded-2xl border border-border">
      <table className="w-full">
        <thead className="border-b border-border text-gray-400">
          <tr>
            <th>Store</th>
            <th>Engine</th>
            <th>Status</th>
            <th>Health</th>
            <th>URL</th>
            <th></th>
          </tr>
        </thead>

        <tbody>
          {stores.map(store => (

            <tr key={store.store_id} className="border-b border-border">

              <td>{store.store_id}</td>
              <td>{store.engine}</td>

              <td>
                <StatusBadge status={store.status}/>
              </td>

              <td>
                {store.status === "READY"
                  ? <HealthBadge health={store.health_status}/>
                  : "-"
                }
              </td>

              <td>
                {store.url
                  ? <a href={store.url} target="_blank" className="text-primary">Visit</a>
                  : "-"
                }
              </td>

              <td className="flex gap-3 justify-end py-2">

                <Eye
                  className="cursor-pointer"
                  onClick={() => onEvents(store.store_id)}
                />

                {store.status === "DELETE_FAILED" && (
                  <RotateCcw
                    className="cursor-pointer text-yellow-400"
                    onClick={() => onRetry(store.store_id)}
                  />
                )}

                {store.status === "DELETED"
                  ? (
                    <Trash2
                      className="cursor-pointer text-red-400"
                      onClick={() => onPurge(store.store_id)}
                    />
                  )
                  : (
                    <Trash2
                      className="cursor-pointer"
                      onClick={() => onDelete(store.store_id)}
                    />
                  )
                }

              </td>

            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
