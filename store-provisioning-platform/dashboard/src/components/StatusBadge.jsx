// Colored status pill for store lifecycle states.
export default function StatusBadge({ status }) {

  const statusColors = {
    READY: "bg-green-500/20 text-green-400",
    PROVISIONING: "bg-yellow-500/20 text-yellow-300",
    FAILED: "bg-red-500/20 text-red-400",
    DELETE_FAILED: "bg-red-700/30 text-red-500",
    DELETING: "bg-orange-500/20 text-orange-300",
    DELETED: "bg-gray-500/20 text-gray-400"
  };

  return (
    <span className={`px-3 py-1 rounded-full text-xs ${statusColors[status]}`}>
      {status}
    </span>
  );
}
