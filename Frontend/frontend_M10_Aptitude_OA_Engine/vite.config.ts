import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";

/**
 * M10 — Aptitude / OA Engine, on its reserved port 5210 (PORTS.txt).
 *
 * This repo holds one module, so this is the app. Platform_Shell mounts the same `src/routes.tsx`
 * (`m10Routes`, at /oa), so what you fix here is what students get.
 */
const API_TARGET = process.env.VITE_API_BASE ?? "http://127.0.0.1:8110";

export default defineConfig({
  plugins: [react(), tailwindcss()],
  optimizeDeps: { exclude: ["@ai/core"] },
  server: {
    port: 5210,
    strictPort: true,
    proxy: {
      "/v1": { target: API_TARGET, changeOrigin: true },
      "/health": { target: API_TARGET, changeOrigin: true },
    },
  },
  preview: { port: 5210, strictPort: true },
});
