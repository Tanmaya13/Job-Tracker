import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

// The browser talks to Vite; Vite forwards API and sign-in calls to Django.
const target = process.env.VITE_API_TARGET ?? "http://127.0.0.1:8000";

export default defineConfig({
  plugins: [react()],
  // Chart.js pushes the single bundle just past 500 kB; this is a small personal app.
  build: {
    chunkSizeWarningLimit: 800,
    // Hide rolldown's "plugin timings" notice (the React plugin is most of this tiny build).
    rolldownOptions: { checks: { pluginTimings: false } },
  },
  css: {
    preprocessorOptions: {
      // Bootstrap 5.3 still uses old Sass features; hide that noise.
      scss: {
        quietDeps: true,
        silenceDeprecations: ["import", "global-builtin", "if-function", "color-functions"],
      },
    },
  },
  server: {
    host: "127.0.0.1",
    port: 5173,
    proxy: {
      // changeOrigin stays false so Django's CSRF origin check sees the browser's origin.
      "/api": { target, changeOrigin: false },
      "/_allauth": { target, changeOrigin: false },
      // Google sends you back here after sign-in; Django finishes the sign-in.
      "/accounts/": { target, changeOrigin: false },
    },
  },
  test: {
    environment: "jsdom",
    include: ["src/**/*.test.{ts,tsx}"], // e2e/*.spec.ts belongs to Playwright
    setupFiles: ["src/test/setup.ts"],
    globals: true,
    // The app shows IST whatever the device zone; tests prove it by running in UTC.
    env: { TZ: "UTC" },
  },
});
