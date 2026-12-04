import { defineConfig, devices } from "@playwright/test";

// Isolated ports (Django 8001, Vite 5174) so the tests never touch a dev server you have running.
// Set E2E_CHANNEL=chrome to use the installed Chrome instead of Playwright's Chromium.
const channel = process.env.E2E_CHANNEL || undefined;

export default defineConfig({
  testDir: "./e2e",
  workers: 1, // one shared SQLite database
  retries: 0,
  reporter: "list",
  use: { baseURL: "http://127.0.0.1:5174", trace: "retain-on-failure", channel },
  projects: [
    { name: "desktop", use: { ...devices["Desktop Chrome"], channel }, testIgnore: /phone/ },
    { name: "phone", use: { ...devices["Pixel 7"], channel }, testMatch: /phone/ },
  ],
  webServer: [
    {
      command: "node e2e/start-backend.mjs",
      url: "http://127.0.0.1:8001/api/v1/csrf",
      reuseExistingServer: false,
      timeout: 120_000,
    },
    {
      command: "npm run dev -- --port 5174 --strictPort",
      url: "http://127.0.0.1:5174",
      reuseExistingServer: false,
      env: { VITE_API_TARGET: "http://127.0.0.1:8001" },
      timeout: 60_000,
    },
  ],
});
