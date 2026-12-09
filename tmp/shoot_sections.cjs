// Usage: node tmp/shoot_sections.cjs <width> <prefix>
const { chromium } = require('/Users/surajpabari/.npm/_npx/31e32ef8478fbf80/node_modules/playwright');
const path = require('node:path');

const width = Number(process.argv[2] || 1440);
const prefix = process.argv[3] || 'section';
const out = path.join(__dirname, '..', 'output', 'playwright');

(async () => {
  const browser = await chromium.launch({
    executablePath: `${process.env.HOME}/Library/Caches/ms-playwright/chromium_headless_shell-1243/chrome-headless-shell-mac-arm64/chrome-headless-shell`
  });
  const page = await browser.newPage({ viewport: { width, height: 900 }, deviceScaleFactor: width < 600 ? 2 : 1 });
  await page.goto('http://localhost:8765/program.html', { waitUntil: 'networkidle' });
  await page.addStyleTag({ content: '.sticky-cta{display:none!important} .js .reveal{opacity:1!important;transform:none!important;transition:none!important}' });
  await page.evaluate(() => document.querySelectorAll('img[loading=lazy]').forEach((img) => { img.loading = 'eager'; }));
  await page.waitForTimeout(500);
  const ids = ['why', 'weeks', 'included', 'facilitator', 'safety', 'waitlist'];
  for (const id of ids) {
    const el = page.locator(`#${id}`);
    const box = await el.boundingBox();
    console.log(id, Math.round(box.height));
    await el.screenshot({ path: path.join(out, `${prefix}-${id}.png`) });
  }
  await browser.close();
})();
