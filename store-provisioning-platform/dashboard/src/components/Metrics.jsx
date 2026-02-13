import {
  Server,
  CheckCircle,
  AlertTriangle,
  Loader,
} from "lucide-react";

export default function Metrics({ stores }) {

  const total = stores.length;
  const ready = stores.filter(s => s.status === "READY").length;
  const provisioning = stores.filter(s => s.status === "PROVISIONING").length;
  const failed = stores.filter(s => s.status === "FAILED").length;

  const card = "bg-card p-4 rounded-xl border border-border flex items-center gap-3";

  return (
    <div className="grid grid-cols-4 gap-4 mb-6">

      <div className={card}>
        <Server />
        <div>
          <div className="text-xs text-gray-400">Total</div>
          <div className="text-lg">{total}</div>
        </div>
      </div>

      <div className={card}>
        <CheckCircle className="text-green-400"/>
        <div>
          <div className="text-xs text-gray-400">Ready</div>
          <div className="text-lg">{ready}</div>
        </div>
      </div>

      <div className={card}>
        <Loader className="text-yellow-400 animate-spin"/>
        <div>
          <div className="text-xs text-gray-400">Provisioning</div>
          <div className="text-lg">{provisioning}</div>
        </div>
      </div>

      <div className={card}>
        <AlertTriangle className="text-red-400"/>
        <div>
          <div className="text-xs text-gray-400">Failed</div>
          <div className="text-lg">{failed}</div>
        </div>
      </div>

    </div>
  );
}
