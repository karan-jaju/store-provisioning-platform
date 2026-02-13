// Main dashboard page: polling list of stores, filters, and actions.
import { useEffect, useState } from "react";
import StoreTable from "../components/StoreTable";
import CreateStoreModal from "../components/CreateStoreModal";
import Metrics from "../components/Metrics";
import EventsModal from "../components/EventsModal";
import { Filter } from "lucide-react";

import {
  fetchStores,
  createStore,
  deleteStore,
  purgeStore
} from "../services/api";

export default function Dashboard() {
  const [stores, setStores] = useState([]);
  const [statusFilter, setStatusFilter] = useState("");
  const [engineFilter, setEngineFilter] = useState("");
  const [eventsStore, setEventsStore] = useState(null);

  async function load() {
    const data = await fetchStores();
    setStores(data);
  }

  useEffect(() => {
    load();
    const interval = setInterval(load, 5000);
    return () => clearInterval(interval);
  }, []);

  const filtered = stores.filter(s =>
    (!statusFilter || s.status === statusFilter) &&
    (!engineFilter || s.engine === engineFilter)
  );

  return (
    <div className="p-10 max-w-6xl mx-auto">
      <h1 className="text-3xl font-bold mb-4">
        Store Orchestration Platform
      </h1>

      <Metrics stores={stores}/>

      <div className="flex gap-4 mb-4 items-center">

        <CreateStoreModal onCreate={createStore}/>

        <div className="flex items-center gap-2 bg-card border border-border p-2 rounded">
            <Filter size={16}/>
            <select
              onChange={(e)=>setStatusFilter(e.target.value)}
              className="bg-card outline-none"
            >
              <option value="">All Status</option>
              <option>READY</option>
              <option>FAILED</option>
              <option>PROVISIONING</option>
              <option>DELETE_FAILED</option>
              <option>DELETED</option>
            </select>
        </div>

        <div className="flex items-center gap-2 bg-card border border-border p-2 rounded">
            <Filter size={16}/>
            <select
              onChange={(e)=>setEngineFilter(e.target.value)}
              className="bg-card outline-none"
            >
              <option value="">All Engines</option>
              <option>woocommerce</option>
              <option>medusa</option>
            </select>
        </div>

      </div>


      <StoreTable
        stores={filtered}
        onDelete={async id => { await deleteStore(id); load(); }}
        onRetry={async id => { await deleteStore(id); load(); }}
        onPurge={async id => { await purgeStore(id); load(); }}
        onEvents={setEventsStore}
        />

      {eventsStore && (
        <EventsModal
          storeId={eventsStore}
          onClose={() => setEventsStore(null)}
        />
      )}
    </div>
  );
}
