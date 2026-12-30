import { defineConfig } from "vitest/config";
import path from "node:path";

// Unit/component tests only (jsdom). Browser e2e + axe stay in Playwright
// (tests/e2e.spec.ts) and run in CI (Phase D) — sandbox has no browser.
export default defineConfig({
  resolve: { alias: { "@": path.resolve(__dirname, ".") } },
  test: {
    environment: "jsdom",
    include: ["components/**/*.test.{ts,tsx}", "lib/**/*.test.{ts,tsx}"],
  },
});
