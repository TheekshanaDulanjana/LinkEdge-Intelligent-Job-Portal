import { defineConfig, devices } from '@playwright/test';

/** Browser tests for the public pages (read-only: nothing is submitted). They use the dev server on port 3000 when it is
 *  already running, otherwise they start one. Next.js allows only one dev server per project folder, so a second port is not used. */
export default defineConfig({
  testDir: './tests/e2e',
  timeout: 60_000,
  retries: 0,
  reporter: [['list'], ['json', { outputFile: '../testing/results/frontend/playwright.json' }]],
  use: { baseURL: 'http://localhost:3000', trace: 'off' },
  webServer: {
    command: 'npx next dev -p 3000',
    url: 'http://localhost:3000',
    reuseExistingServer: true,
    timeout: 180_000,
  },
  projects: [{ name: 'chrome', use: { ...devices['Desktop Chrome'], channel: 'chrome' } }],
});
