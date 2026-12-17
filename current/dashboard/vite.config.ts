import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";

const proxy = { "/api": "http://127.0.0.1:8765" };

export default defineConfig({
  base: "/iot-monitoring/",
  plugins: [react(), tailwindcss()],
  server: { proxy, port: 18764, strictPort: true },
  preview: { proxy, port: 18764, strictPort: true },
  build: {
    rollupOptions: {
      output: {
        manualChunks: { charts: ["recharts"], icons: ["lucide-react"] },
      },
    },
  },
});
