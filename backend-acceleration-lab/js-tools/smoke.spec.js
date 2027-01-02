const { test, expect } = require('@playwright/test');

test('FastAPI health endpoint', async ({ page }) => {
    const response = await page.goto('http://127.0.0.1:8000/health');
    expect(response.status()).toBe(200);
    expect(await response.json()).toEqual({ status: 'ok' });
});

test('Mock API response', async ({ page }) => {
    await page.route('**/health', route => route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({ status: 'mock-ok' })
    }));

    const response = await page.goto('http://127.0.0.1:8000/health');
    expect(await response.json()).toEqual({ status: 'mock-ok' });
});
