// Modal listing store lifecycle events in reverse chronological order.
import { useEffect, useState } from "react";
import { fetchEvents } from "../services/api";

export default function EventsModal({ storeId, onClose }) {
  const [events, setEvents] = useState([]);

  useEffect(() => {
    fetchEvents(storeId).then(setEvents);
  }, []);

  return (
    <div className="fixed inset-0 bg-black/70 flex justify-center items-center">
      <div className="bg-card w-2/3 p-6 rounded-xl">
        <h2 className="text-xl mb-4">Events - {storeId}</h2>

        <div className="max-h-96 overflow-y-auto space-y-2">
          {events.map(e => (
            <div key={e.id} className="border-b border-border pb-2">
              <div className="text-sm text-gray-400">{e.actor}</div>
              <div>{e.event}</div>
              <div className="text-xs text-gray-500">{e.message}</div>
            </div>
          ))}
        </div>

        <button
          className="mt-4 bg-primary px-4 py-2 rounded"
          onClick={onClose}
        >
          Close
        </button>
      </div>
    </div>
  );
}
