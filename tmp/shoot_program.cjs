// Usage: node tmp/shoot_program.cjs <prefix>
const { chromium } = require('/Users/surajpabari/.npm/_npx/31e32ef8478fbf80/node_modules/playwright');
const path = require('node:path');

const prefix = process.argv[2] || 'program';
const out = path.join(__dirname, '..', 'output', 'playwright');
const sizes = { mobile: [390, 844], tablet: [820, 1180], desktop: [1440, 900] };

(async () => {
  const browser = await chromium.launch({
    executablePath: `${process.env.HOME}/Library/Caches/ms-playwright/chromium_headless_shell-1243/chrome-headless-shell-mac-arm64/chrome-headless-shell`
  });
  for (const [name, [width, height]] of Object.entries(sizes)) {
    const page = await browser.newPage({ viewport: { width, height }, deviceScaleFactor: name === 'mobile' ? 2 : 1 });
    await page.goto('http://localhost:8765/program.html', { waitUntil: 'networkidle' });
    await page.screenshot({ path: path.join(out, `${prefix}-${name}-fold.png`) });
    await page.evaluate(() => document.querySelectorAll('.reveal').forEach((el) => el.classList.add('is-visible')));
    await page.addStyleTag({ content: '.sticky-cta{display:none!important} .js .reveal{transition:none!important}' });
    await page.waitForTimeout(300);
    await page.screenshot({ path: path.join(out, `${prefix}-${name}-full.png`), fullPage: true });
    const h = await page.evaluate(() => document.documentElement.scrollHeight);
    console.log(name, 'height', h);
    await page.close();
  }
  await browser.close();
})();
