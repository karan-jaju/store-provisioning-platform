// API client for the control-plane endpoints.
// Base URL is aligned with Helm ingress host for the API service.
import axios from "axios";

const api = axios.create({
  baseURL: "http://api.localtest.me:8080",
});

/** Fetch all stores (poll-friendly). */
export const fetchStores = async () => {
  const res = await api.get("/stores");
  return res.data;
};

/** Create a new store for a given engine (woocommerce|medusa). */
export const createStore = async (engine) => {
  const res = await api.post(`/stores?engine=${engine}`);
  return res.data;
};

/** Begin deletion of a store (async). */
export const deleteStore = async (id) => {
  await api.delete(`/stores/${id}`);
};

/** Purge store metadata after status becomes DELETED. */
export const purgeStore = async (id) => {
  await api.delete(`/stores/${id}/purge`);
};

/** Fetch lifecycle events for a store to display in the UI. */
export const fetchEvents = async (id) => {
  const res = await api.get(`/stores/${id}/events`);
  return res.data;
};
