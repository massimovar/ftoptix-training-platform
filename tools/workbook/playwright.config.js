const { defineConfig } = require('@playwright/test');
module.exports = defineConfig({
  testDir: './tests/browser',
  fullyParallel: true, // all the tests are in one file: without this they would still run one at a time
  workers: 4,
  timeout: 30000,
  use: { browserName: 'chromium', viewport: { width: 1440, height: 1000 }, screenshot: 'only-on-failure' },
  webServer: {
    command: 'node tests/serve_course.js',
    url: 'http://127.0.0.1:18374/training/index.html',
    reuseExistingServer: false,
    timeout: 15000,
  },
});
