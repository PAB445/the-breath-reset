// Exercises the program waitlist with the Google endpoint intercepted (no live submissions).
const { chromium } = require('/Users/surajpabari/.npm/_npx/31e32ef8478fbf80/node_modules/playwright');
const assert = require('node:assert/strict');
const path = require('node:path');

const out = path.join(__dirname, '..', 'output', 'playwright');
const URL = 'http://localhost:8765/program.html';

(async () => {
  const browser = await chromium.launch({
    executablePath: `${process.env.HOME}/Library/Caches/ms-playwright/chromium_headless_shell-1243/chrome-headless-shell-mac-arm64/chrome-headless-shell`
  });

  const open = async (handler) => {
    const page = await browser.newPage({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2 });
    const errors = [];
    page.on('pageerror', (e) => errors.push(e.message));
    page.on('console', (m) => { if (m.type() === 'error' && !/googletagmanager|fonts/.test(m.text())) errors.push(m.text()); });
    const posted = [];
    await page.route('https://script.google.com/**', async (route) => {
      posted.push(route.request().postData());
      await handler(route);
    });
    await page.route('https://www.googletagmanager.com/**', (route) => route.fulfill({ status: 204, body: '' }));
    await page.goto(URL, { waitUntil: 'networkidle' });
    return { page, errors, posted };
  };

  // Every waitlist link points at the single form.
  {
    const { page } = await open((r) => r.abort());
    const hrefs = await page.$$eval('a', (as) => as.filter((a) => a.textContent.trim() === 'Register for the free intro session').map((a) => a.getAttribute('href')));
    console.log('waitlist links:', hrefs);
    assert.ok(hrefs.length > 0);
    assert.ok(hrefs.every((h) => h === '#waitlist' || h === 'program.html#waitlist'));
    assert.equal(await page.locator('form[data-waitlist]').count(), 1);
    for (const id of ['why', 'weeks', 'included', 'facilitator', 'suitability', 'waitlist']) assert.equal(await page.locator(`#${id}`).count(), 1, id);
    const headings = await page.$$eval('h1, h2, h3', (hs) => hs.map((h) => `${h.tagName} ${h.textContent.trim()}`));
    console.log(headings.join('\n'));
    const noAlt = await page.$$eval('img', (imgs) => imgs.filter((i) => !i.hasAttribute('alt')).length);
    assert.equal(noAlt, 0);
    await page.close();
  }

  // Validation: empty and invalid fields never reach the endpoint.
  {
    const { page, posted } = await open((r) => r.abort());
    await page.click('#waitlist button[type=submit]');
    assert.equal(posted.length, 0);
    assert.equal(await page.$eval('#wl-first-name', (el) => el.validity.valueMissing), true);
    await page.fill('#wl-first-name', 'Sam');
    await page.fill('#wl-program', 'not-an-email');
    await page.click('#waitlist button[type=submit]');
    await page.waitForTimeout(300);
    assert.equal(posted.length, 0);
    assert.equal(await page.$eval('#wl-program', (el) => el.validity.typeMismatch), true);
    console.log('PASS validation');
    await page.close();
  }

  // Success: confirmation copy, hidden fields, analytics event.
  {
    const { page, posted, errors } = await open((r) => r.fulfill({ status: 200, contentType: 'application/json', body: '{"ok":true}' }));
    await page.fill('#wl-first-name', 'Sam');
    await page.fill('#wl-program', 'sam@example.com');
    await page.click('#waitlist button[type=submit]');
    await page.waitForSelector('form.is-done');
    const body = new URLSearchParams(posted[0]);
    assert.equal(body.get('first_name'), 'Sam');
    assert.equal(body.get('email'), 'sam@example.com');
    assert.equal(body.get('list'), 'Six-week programme');
    assert.equal(body.get('source'), 'index.html');
    assert.equal(body.get('consent'), 'yes');
    const status = await page.textContent('#waitlist .waitlist-status');
    assert.equal(status, 'Thanks, I’ve received your registration for the free intro session on 4 February 2028 at 6:15pm. I’ll email you to confirm your place.');
    assert.equal(await page.textContent('#waitlist button[type=submit]'), 'Registration received');
    const stale = await page.evaluate(() => /waitlist|on the list|session invite|receive an invitation/i.test(document.querySelector('main').innerText));
    assert.equal(stale, false);
    const events = await page.evaluate(() => window.dataLayer.filter((e) => e && e.event === 'waitlist_signup'));
    assert.equal(events.length, 1);
    console.log('dataLayer event:', JSON.stringify(events[0]));
    await page.locator('#waitlist').scrollIntoViewIfNeeded();
    await page.locator('#waitlist').screenshot({ path: path.join(out, 'form-success-mobile.png') });
    assert.deepEqual(errors, []);
    console.log('PASS success');
    await page.close();
  }

  // Error: backend failure shows the fallback message and allows a retry.
  {
    const { page } = await open((r) => r.fulfill({ status: 200, contentType: 'application/json', body: '{"ok":false}' }));
    await page.fill('#wl-first-name', 'Sam');
    await page.fill('#wl-program', 'sam@example.com');
    await page.click('#waitlist button[type=submit]');
    await page.waitForFunction(() => /didn.t go through/.test(document.querySelector('#waitlist .waitlist-status').textContent));
    assert.equal(await page.$eval('#waitlist button[type=submit]', (b) => b.disabled), false);
    await page.locator('#waitlist form').screenshot({ path: path.join(out, 'form-error-mobile.png') });
    console.log('PASS error');
    await page.close();
  }

  await browser.close();
})().catch((e) => { console.error(e); process.exit(1); });
