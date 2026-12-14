import { defineConfig } from "vitest/config";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";
import path from "node:path";

export default defineConfig({
  plugins: [react(), tailwindcss()],
  resolve: { alias: { "@": path.resolve(__dirname, "src") } },
  build: {
    target: "es2022",
    chunkSizeWarningLimit: 900,
    rollupOptions: {
      output: {
        manualChunks: {
          react: ["react", "react-dom", "react-router"],
          echarts: ["echarts/core", "echarts/charts", "echarts/components", "echarts/renderers"],
          leaflet: ["leaflet", "react-leaflet"],
        },
      },
    },
  },
  test: { environment: "jsdom", include: ["tests/**/*.test.ts?(x)"] },
});
