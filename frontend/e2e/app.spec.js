import { expect, test } from '@playwright/test';

test('real model prediction, history, insights, and mobile layout', async ({ page }) => {
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  await page.goto('/');
  await expect(page.getByRole('heading', { name: 'Good mail in. Spam out.' })).toBeVisible();
  await page.getByRole('button', { name: 'Spam email' }).click();
  await expect(page.getByRole('button', { name: 'Analyze email' })).toBeEnabled();
  await page.getByLabel('Save result to history').check();
  await page.getByRole('button', { name: 'Analyze email' }).click();
  await expect(page.getByRole('heading', { name: /Likely (spam|legitimate)/ })).toBeVisible();
  await page.getByRole('button', { name: 'Scan history' }).click();
  await expect(page.locator('tbody tr')).not.toHaveCount(0);
  await page.getByRole('button', { name: 'Clear history' }).click();
  await expect(page.getByText('No saved scans yet')).toBeVisible();
  await page.getByRole('button', { name: 'Model insights' }).click();
  await expect(page.getByRole('heading', { name: 'Confusion matrix' })).toBeVisible();
  await page.getByRole('button', { name: 'Email analyzer' }).click();
  await page.setViewportSize({ width: 390, height: 844 });
  await expect(page.getByLabel('Email content')).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
  await page.screenshot({ path: 'test-results/mobile.png', fullPage: true });
  await page.setViewportSize({ width: 1440, height: 1000 });
  await page.goto('/');
  await expect(page.locator('.sidebar-bottom')).toContainText('Model ready');
  await page.screenshot({ path: 'test-results/desktop.png', fullPage: true });
  expect(errors).toEqual([]);
});
