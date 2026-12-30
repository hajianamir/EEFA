import { defineConfig } from "@playwright/test";

// E2E + axe accessibility gate (Phase C, D25/D28).
// Local: `npm run build && npm run e2e` (starts the production server).
// CI: set E2E_BASE_URL to the deployed preview and the webServer is skipped.
export default defineConfig({
  testDir: "./tests",
  testMatch: "e2e.spec.ts",
  timeout: 90_000,
  fullyParallel: false,
  workers: 1,
  reporter: "list",
  use: {
    baseURL: process.env.E2E_BASE_URL || "http://127.0.0.1:3000",
    trace: "retain-on-failure",
  },
  webServer: process.env.E2E_BASE_URL
    ? undefined
    : {
        command: "npm run start",
        url: "http://127.0.0.1:3000/login",
        timeout: 180_000,
        reuseExistingServer: true,
      },
});
