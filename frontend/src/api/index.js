import axios from "axios";
const api = axios.create({ baseURL: "/api", timeout: 60000, headers: { "Content-Type": "application/json" } });
export default api;

export const getMarkets = () => api.get("/market/");
export const getMarket = (symbol) => api.get(`/market/${symbol}`);

export const armOrder = (data) => api.post("/order/arm", data);
export const cancelOrder = (id) => api.post(`/order/${id}/cancel`);
export const listOrders = (status = null) => api.get("/order/", { params: status ? { status } : {} });
export const evaluateOrders = () => api.post("/order/evaluate");
export const getReleases = () => api.get("/order/releases");
export const composeStrategy = (intent) => api.post("/order/compose", { intent });

export const createGuard = (data) => api.post("/defense/guard", data);
export const cancelGuard = (id) => api.post(`/defense/${id}/cancel`);
export const listGuards = () => api.get("/defense/");
export const evaluateGuards = () => api.post("/defense/evaluate");
