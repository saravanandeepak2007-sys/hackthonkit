const path = require('node:path');
const toolsRoot = process.env.LAB_TOOLS_ROOT || path.resolve(__dirname, '..');
const { test, expect } = require(path.join(toolsRoot, 'js-tools/node_modules/@playwright/test'));

test('Chromium renders the fixture and makes a real API request', async ({ page }) => {
  test.skip(!process.env.LAB_BASE_URL, 'Live loopback transport unavailable');
  await page.goto('/');
  await expect(page.getByRole('heading')).toHaveText('Backend rehearsal');
  const health = await page.evaluate(async () => (await fetch('/health')).json());
  expect(health).toEqual({ status: 'mock-ok' });
});

test('browser API route interception supplies a deterministic mock', async ({ page }) => {
  await page.route('**/health', route => route.fulfill({
    status: 200, contentType: 'application/json', body: JSON.stringify({ status: 'browser-mock' }),
  }));
  const response = await page.goto('http://fixture.invalid/health');
  expect(await response.json()).toEqual({ status: 'browser-mock' });
});

test('Chromium renders a local page without network access', async ({ page }) => {
  await page.setContent('<!doctype html><h1>Backend rehearsal</h1><button>Ready</button>');
  await expect(page.getByRole('heading')).toHaveText('Backend rehearsal');
  await expect(page.getByRole('button', { name: 'Ready' })).toBeVisible();
});

test('browser API CRUD reaches the loopback FastAPI server', async ({ request }) => {
  test.skip(!process.env.LAB_BASE_URL, 'Live loopback transport unavailable');
  const created = await request.post('/items', { data: { name: 'playwright' } });
  expect(created.status()).toBe(201);
  const item = await created.json();
  expect((await request.get(`/items/${item.id}`)).status()).toBe(200);
  expect((await request.patch(`/items/${item.id}`, { data: { name: 'updated', done: true } })).status()).toBe(200);
  expect((await request.delete(`/items/${item.id}`)).status()).toBe(204);
  expect((await request.get(`/items/${item.id}`)).status()).toBe(404);
});
