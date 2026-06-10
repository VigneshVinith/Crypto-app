import axios from "axios";

const api = axios.create({ baseURL: "http://localhost:8000" });

export const getMarkets = () => api.get("/markets").then(r => r.data);
export const getPrice = (symbol) => api.get(`/markets/prices?symbol=${symbol}`).then(r => r.data);
export const getHistory = (symbol, limit = 100) =>
  api.get(`/markets/history?symbol=${symbol}&limit=${limit}`).then(r => r.data);
export const getAnalytics = (window = 7) =>
  api.get(`/analytics?window=${window}`).then(r => r.data);
export const runStrategy = (payload) => api.post("/strategy/run", payload).then(r => r.data);
export const getStrategyResults = (symbol) =>
  api.get(`/strategy/results${symbol ? `?symbol=${symbol}` : ""}`).then(r => r.data);
