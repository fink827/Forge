import { defineConfig, devices } from "@playwright/test";

// End-to-end tests drive the real app: real backend, real CAD kernel, no mocks.
// Servers are started automatically (or reused if already running).
export default defineConfig({
  testDir: "./e2e",
  timeout: 120_000,
  expect: { timeout: 30_000 },
  fullyParallel: false,
  workers: 1,
  reporter: [["list"]],
  use: { baseURL: "http://localhost:3000", viewport: { width: 1440, height: 900 }, trace: "retain-on-failure" },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"], viewport: { width: 1440, height: 900 } } }],
  webServer: [
    { command: "bash ../backend/run.sh", url: "http://127.0.0.1:8000/api/health", reuseExistingServer: true, timeout: 180_000,
      env: { FORGE_RATE_AI: "0", FORGE_RATE_CAD: "0" } },
    { command: "npm run dev", url: "http://localhost:3000", reuseExistingServer: true, timeout: 180_000 },
  ],
});
