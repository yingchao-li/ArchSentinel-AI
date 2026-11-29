import { defineConfig, devices } from '@playwright/test'

export default defineConfig({
  testDir: './e2e',
  timeout: 30_000,
  fullyParallel: false,
  retries: 0,
  reporter: 'list',
  use: { baseURL: 'http://127.0.0.1:4173', trace: 'retain-on-failure', screenshot: 'only-on-failure' },
  webServer: [
    { command: 'ARCHSENTINEL_CORS_ORIGINS=http://127.0.0.1:4173 .venv/bin/uvicorn archsentinel.main:app --app-dir apps/api --host 127.0.0.1 --port 8011', url: 'http://127.0.0.1:8011/api/v1/health', reuseExistingServer: true },
    { command: 'VITE_API_URL=http://127.0.0.1:8011/api/v1 npm run dev -- --host 127.0.0.1 --port 4173', url: 'http://127.0.0.1:4173', reuseExistingServer: true },
  ],
  projects: [{ name: 'chromium', use: { ...devices['Desktop Chrome'] } }],
})

