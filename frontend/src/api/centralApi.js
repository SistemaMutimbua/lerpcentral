// src/api/centralApi.js
import axios from "axios";

const API = axios.create({
  baseURL: import.meta.env.VITE_API_URL || "http://localhost:8000/api/",
  headers: { "Content-Type": "application/json" },
});

// USERS
export const fetchUsers = () => API.get("central-users/");
export const resetPassword = (id) => API.post(`central-users/${id}/reset_password/`);

// INSTALLATION REQUESTS
export const fetchInstallationRequests = () => API.get("installation-requests/");
export const approveRequest = (id) => API.post(`installation-requests/${id}/approve/`);
export const rejectRequest = (id) => API.post(`installation-requests/${id}/reject/`);

// SCHOOLS
export const fetchSchools = () => API.get("client-schools/");
export const markReunion = (id, date) =>
  API.post(`client-schools/${id}/mark_reunion/`, { date });
export const closeDeal = (id, data) =>
  API.post(`client-schools/${id}/close_deal/`, data);

// LICENSES
export const fetchPlans = () => API.get("license-plans/");
export const fetchSubscriptions = () => API.get("license-subscriptions/");

// INVOICES
export const fetchInvoices = () => API.get("invoices/");
export const payInvoice = (id, method) => API.post(`invoices/${id}/pay/`, { method });

// ALERTS
export const fetchAlerts = () => API.get("license-alerts/");

// LOGS
export const fetchLogs = () => API.get("system-logs/");

export default API;
