import { defineConfig, devices } from '@playwright/test';
import path from 'node:path';

const python = path.resolve(
  '..',
  '.venv',
  process.platform === 'win32' ? 'Scripts/python.exe' : 'bin/python',
);
export default defineConfig({
  testDir: './e2e',
  fullyParallel: false,
  workers: 1,
  timeout: 60000,
  expect: { timeout: 10000 },
  reporter: 'list',
  use: {
    baseURL: 'http://127.0.0.1:4300',
    trace: 'retain-on-failure',
    screenshot: 'only-on-failure',
  },
  projects: [{ name: 'chromium', use: { ...devices['Desktop Chrome'] } }],
  webServer: [
    {
      command: `"${python}" e2e/server.py`,
      url: 'http://127.0.0.1:8800/health',
      reuseExistingServer: false,
      timeout: 60000,
    },
    {
      command: 'npm run start -- --port 4300',
      url: 'http://127.0.0.1:4300',
      env: { CLAIMDESK_API_TARGET: 'http://127.0.0.1:8800' },
      reuseExistingServer: false,
      timeout: 120000,
    },
  ],
});
