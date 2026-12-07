// WCAG 2.2 AA automated audit with axe-core (Playwright + system Edge/Chrome).
// Setup (outside the repo):  mkdir %TEMP%\a11y && cd %TEMP%\a11y && npm i playwright-core @axe-core/playwright
// Run:  set A11Y_DIR=%TEMP%\a11y && node scripts\a11y-audit.cjs   (frontend must run on :3000)
const path = require('path');
const fs = require('fs');
const base = process.env.A11Y_DIR || path.join(process.env.TEMP || '.', 'a11y');
const { chromium } = require(path.join(base, 'node_modules', 'playwright-core'));
const { AxeBuilder } = require(path.join(base, 'node_modules', '@axe-core/playwright'));

const ORIGIN = process.env.ORIGIN || 'http://localhost:3000';
const PAGES = (process.env.PAGES || '/,/jobs,/login,/register,/forgot-password,/privacy-policy,/terms-of-use').split(',');
const TAGS = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'];

(async () => {
  const browser = await chromium.launch({ channel: process.env.CHANNEL || 'msedge', headless: true });
  const out = [];
  for (const p of PAGES) {
    const context = await browser.newContext({ viewport: { width: 1280, height: 900 } });
    const page = await context.newPage();
    try {
      await page.goto(ORIGIN + p, { waitUntil: 'networkidle', timeout: 60000 });
      await page.waitForTimeout(1500);
      const r = await new AxeBuilder({ page }).withTags(TAGS).analyze();
      out.push({ page: p, violations: r.violations.map(v => ({ id: v.id, impact: v.impact, help: v.help, nodes: v.nodes.length, sample: v.nodes[0] && v.nodes[0].target.join(' '),
        details: v.nodes.slice(0, 12).map(n => ({ target: n.target.join(' '), html: n.html.slice(0, 110), data: n.any[0] && n.any[0].data && { fg: n.any[0].data.fgColor, bg: n.any[0].data.bgColor, ratio: n.any[0].data.contrastRatio, expected: n.any[0].data.expectedContrastRatio } })) })) });
    } catch (e) {
      out.push({ page: p, error: String(e.message).slice(0, 160) });
    }
    await page.close();
  }
  await browser.close();
  fs.writeFileSync(path.join(base, 'axe-results.json'), JSON.stringify(out, null, 2));
  for (const o of out) {
    if (o.error) { console.log(o.page, 'ERROR', o.error); continue; }
    console.log(o.page, o.violations.length ? o.violations.map(v => `${v.id}(${v.impact},${v.nodes})`).join(' ') : 'no violations');
  }
})();
