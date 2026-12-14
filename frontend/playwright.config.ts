import { defineConfig } from "@playwright/test";

export default defineConfig({
  testDir: "tests/e2e",
  use: { baseURL: "http://127.0.0.1:4173", trace: "off", launchOptions: { executablePath: process.env.CHROMIUM_PATH || undefined, args: ["--no-sandbox"] } },
  webServer: { command: "npm run preview", url: "http://127.0.0.1:4173", reuseExistingServer: true },
});
