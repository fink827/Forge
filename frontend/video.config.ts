import { defineConfig, devices } from "@playwright/test";

// Demo video: `npm run demo-video` → ../docs/demo/forge-demo.webm
// Records the real app (real backend + CAD kernel, headless WebGL) with on-screen captions.
export default defineConfig({
  testDir: "./video",
  timeout: 900_000,
  expect: { timeout: 180_000 },
  workers: 1,
  reporter: [["list"]],
  outputDir: "./test-results/video",
  use: {
    ...devices["Desktop Chrome"],
    baseURL: "http://localhost:3000",
    viewport: { width: 1600, height: 900 },
    deviceScaleFactor: 1,
    video: { mode: "on", size: { width: 1600, height: 900 } },
    launchOptions: { args: ["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"] },
  },
  webServer: [
    { command: "bash ../backend/run.sh", url: "http://127.0.0.1:8000/api/health", reuseExistingServer: true, timeout: 180_000,
      env: { FORGE_RATE_AI: "0", FORGE_RATE_CAD: "0" } },
    { command: "npm run dev", url: "http://localhost:3000", reuseExistingServer: true, timeout: 180_000 },
  ],
});
