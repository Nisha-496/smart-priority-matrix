import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// During development, /api requests are forwarded to the FastAPI server.
export default defineConfig({
  plugins: [react()],
  server: { proxy: { "/api": "http://127.0.0.1:8000" } },
});
