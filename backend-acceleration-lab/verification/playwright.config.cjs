const path = require('node:path');
const toolsRoot = process.env.LAB_TOOLS_ROOT || path.resolve(__dirname, '..');
const { defineConfig } = require(path.join(toolsRoot, 'js-tools/node_modules/@playwright/test'));
module.exports = defineConfig({
  testDir: __dirname,
  testMatch: 'browser.spec.cjs',
  workers: 1,
  retries: 0,
  reporter: 'list',
  outputDir: process.env.LAB_BROWSER_OUTPUT || './browser-results',
  use: { browserName: 'chromium', headless: true, baseURL: process.env.LAB_BASE_URL },
});
