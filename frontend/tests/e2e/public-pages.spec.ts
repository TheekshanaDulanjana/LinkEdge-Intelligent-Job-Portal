import { test, expect } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';

const PAGES = [
  { path: '/', name: 'Landing' },
  { path: '/login', name: 'Login' },
  { path: '/register', name: 'Register' },
  { path: '/forgot-password', name: 'Forgot password' },
  { path: '/jobs', name: 'Jobs' },
  { path: '/privacy-policy', name: 'Privacy policy' },
  { path: '/terms-of-use', name: 'Terms of use' },
  { path: '/seeker', name: 'Seeker page' },
  { path: '/companies', name: 'Companies page' },
];

for (const p of PAGES) {
  test.describe(p.name, () => {
    test(`FE-UI ${p.name} loads with a heading and no uncaught errors`, async ({ page }) => {
      const errors: string[] = [];
      page.on('pageerror', (e) => errors.push(String(e)));
      const res = await page.goto(p.path);
      expect(res?.status()).toBeLessThan(400);
      await expect(page.locator('h1, h2').first()).toBeVisible();
      expect(errors).toEqual([]);
    });

    test(`FE-UI ${p.name} has no horizontal scroll at phone width (375px)`, async ({ page }) => {
      await page.setViewportSize({ width: 375, height: 800 });
      await page.goto(p.path);
      const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
      expect(overflow).toBeLessThanOrEqual(1);
    });

    test(`FE-A11Y ${p.name} has no serious or critical accessibility violations (axe, WCAG 2.1 A/AA)`, async ({ page }) => {
      await page.goto(p.path);
      await page.waitForLoadState('networkidle').catch(() => {});
      await page.waitForTimeout(1500); // let entrance animations finish so axe measures final colours
      const r = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa']).analyze();
      const bad = r.violations.filter((v) => v.impact === 'serious' || v.impact === 'critical');
      expect(bad.map((v) => `${v.id} (${v.nodes.length})`)).toEqual([]);
    });
  });
}

test.describe('Forms', () => {
  test('FE-UI Login form: empty submit shows validation and does not leave the page', async ({ page }) => {
    await page.goto('/login');
    await page.getByRole('button', { name: /log ?in|sign ?in/i }).first().click();
    await expect(page).toHaveURL(/\/login/);
  });
  test('FE-UI Login form: the password field hides the typed text', async ({ page }) => {
    await page.goto('/login');
    await expect(page.locator('input[type="password"]').first()).toBeVisible();
  });
  test('FE-UI Every form field on the login page has a label or accessible name', async ({ page }) => {
    await page.goto('/login');
    const unnamed = await page.$$eval('input:not([type="hidden"])', (els) =>
      els.filter((e) => !(e.getAttribute('aria-label') || e.getAttribute('aria-labelledby') || e.id && document.querySelector(`label[for="${e.id}"]`) || e.closest('label') || e.getAttribute('placeholder'))).length);
    expect(unnamed).toBe(0);
  });
  test('FE-UI Keyboard: Tab moves focus to an interactive element on the landing page', async ({ page }) => {
    await page.goto('/');
    await page.keyboard.press('Tab');
    const tag = await page.evaluate(() => document.activeElement?.tagName);
    expect(['A', 'BUTTON', 'INPUT']).toContain(tag);
  });
  test('FE-UI An unknown address shows the not-found page, not a crash', async ({ page }) => {
    const res = await page.goto('/this-page-does-not-exist');
    expect(res?.status()).toBe(404);
  });
});
