import { defineConfig } from '@playwright/test';

export default defineConfig({
  testDir: './tests',
  fullyParallel: false,
  workers: 1,
  timeout: 30_000,
  use: {
    baseURL: process.env.FIRERED_SAMPLE_URL,
    channel: process.env.FIRERED_SAMPLE_BROWSER || undefined,
    viewport: { width: 1440, height: 1020 },
    trace: 'retain-on-failure',
  },
});
