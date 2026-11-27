import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// In development the browser talks to Vite on port 5173. Requests that start
// with /api are forwarded to FastAPI on port 8000, so the frontend code never
// needs to know where the backend lives.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: { "/api": "http://localhost:8000" },
  },
});
