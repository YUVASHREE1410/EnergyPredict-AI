import axios from "axios";

const configuredApiUrl = import.meta.env.VITE_API_URL?.trim();
const localDevelopmentApiUrl = import.meta.env.DEV
  ? "http://127.0.0.1:8000/api"
  : "";

if (import.meta.env.PROD) {
  if (!configuredApiUrl) {
    throw new Error("Set VITE_API_URL to the deployed API base URL, including /api.");
  }
  const apiUrl = new URL(configuredApiUrl);
  if (
    apiUrl.protocol !== "https:" ||
    ["localhost", "127.0.0.1", "::1"].includes(apiUrl.hostname) ||
    !apiUrl.pathname.replace(/\/$/, "").endsWith("/api")
  ) {
    throw new Error("Production VITE_API_URL must use HTTPS, end in /api, and cannot point to localhost.");
  }
}

const api = axios.create({
  baseURL: configuredApiUrl || localDevelopmentApiUrl,
  timeout: 30000,
});

export function errorMessage(error) {
  return error?.response?.data?.detail || error?.message || "Unexpected API error.";
}

export default api;
