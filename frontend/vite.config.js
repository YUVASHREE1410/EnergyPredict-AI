import { defineConfig, loadEnv } from "vite";
import react from "@vitejs/plugin-react";

function validateProductionApiUrl(mode) {
  if (mode !== "production") return;
  const apiUrlValue = loadEnv(mode, process.cwd(), "").VITE_API_URL?.trim();
  if (!apiUrlValue) {
    throw new Error("Set VITE_API_URL to the deployed HTTPS API base URL, including /api.");
  }
  const apiUrl = new URL(apiUrlValue);
  if (
    apiUrl.protocol !== "https:" ||
    ["localhost", "127.0.0.1", "::1"].includes(apiUrl.hostname) ||
    !apiUrl.pathname.replace(/\/$/, "").endsWith("/api")
  ) {
    throw new Error("Production VITE_API_URL must use HTTPS, end in /api, and cannot point to localhost.");
  }
}

export default defineConfig(({ mode }) => {
  validateProductionApiUrl(mode);
  return {
    plugins: [react()],
    build: {
      rollupOptions: {
        output: {
          manualChunks(id) {
            if (id.includes("node_modules/recharts")) return "charts";
            if (id.includes("node_modules/react")) return "react-vendor";
            if (id.includes("node_modules/lucide-react")) return "icons";
          },
        },
      },
    },
  };
});
