import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Preserve the browser-facing Host so the loopback backend can validate Origin.
const proxy = {
  "/api": { target: process.env.BALAJI_API_URL || "http://127.0.0.1:8000", changeOrigin: false },
};

export default defineConfig({
  plugins: [react()],
  server: { host: "127.0.0.1", proxy },
  preview: { host: "127.0.0.1", proxy },
});
