import axios from "axios";

const API_BASE = import.meta.env.VITE_API_URL;

export const fetchStores = async () => {
  const res = await api.get("/stores");
  return res.data;
};

export const createStore = async (engine) => {
  const res = await api.post(`/stores?engine=${engine}`);
  return res.data;
};

export const deleteStore = async (id) => {
  await api.delete(`/stores/${id}`);
};

export const purgeStore = async (id) => {
  await api.delete(`/stores/${id}/purge`);
};

export const fetchEvents = async (id) => {
  const res = await api.get(`/stores/${id}/events`);
  return res.data;
};
