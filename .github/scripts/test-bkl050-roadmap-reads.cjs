'use strict';
const assert = require('node:assert/strict');
const { chromium } = require('playwright');
const base = process.env.DSG_TEST_BASE_URL;
const baseline = process.env.DSG_ROADMAP_BASELINE === '1';

(async () => {
  const browser = await chromium.launch({ channel: process.env.DSG_BROWSER_CHANNEL || undefined });
  try {
    for (const [path, selector] of [
      ['', '[data-home-current-package]'],
      ['documentation/', '[data-doc-kpi-current-package]'],
      ['roadmap/', '[data-roadmap-waves]'],
      ['project/BACKLOG/', null]
    ]) {
      const page = await browser.newPage();
      const requests = [];
      let pkg;
      await page.addInitScript(() => {
        const original = window.fetch;
        window.roadmapModes = [];
        window.fetch = function (url, options) {
          if (String(url).endsWith('/roadmap.json')) window.roadmapModes.push(options?.cache);
          return original.apply(this, arguments);
        };
      });
      await page.route('**/*', async route => {
        const url = route.request().url();
        if (!url.startsWith(base)) return route.abort();
        if (!url.endsWith('/data/roadmap.json')) return route.continue();
        requests.push(url);
        const response = await route.fetch();
        const json = await response.json();
        pkg ??= json.currentPackage;
        if (!path && requests.length > (baseline ? 2 : 1)) json.currentPackage = 'TEST-REFRESH';
        return route.fulfill({ response, json });
      });
      await Promise.all([
        page.waitForResponse(r => r.url().endsWith('/data/roadmap.json') && r.status() === 200),
        page.goto(base + path, { waitUntil: 'domcontentloaded' })
      ]);
      await page.waitForFunction(pkg => document.querySelector('[data-dsg-current-package]')?.textContent === pkg, pkg);
      if (selector) await page.waitForFunction(([sel, pkg]) => {
        const el = document.querySelector(sel);
        return sel === '[data-roadmap-waves]' ? !!el?.children.length : el?.textContent === pkg;
      }, [selector, pkg]);
      const count = baseline && selector ? 2 : 1;
      assert.equal(requests.length, count, path);
      if (!path) {
        await page.locator('[data-home-refresh]').click();
        await page.waitForFunction(() => document.querySelector('[data-home-current-package]').textContent === 'TEST-REFRESH');
        assert.equal(requests.length, count + 1);
      }
      assert.deepEqual(await page.evaluate(() => window.roadmapModes), requests.map(() => 'no-store'));
      console.log(path || '/', count, 'initial requests', requests.length, 'total');
      if (!baseline && !selector) {
        const cases = await page.evaluate(async () => {
          const read = window.DSG.initialRoadmap;
          let calls = 0;
          const fresh = async () => ++calls;
          const first = read('a', 'navigation', fresh);
          const second = read('a', 'page', fresh);
          const paired = first === second;
          const next = await read('a', 'page', fresh);
          const other = await read('b', 'navigation', fresh);
          const repeated = await read('b', 'navigation', fresh);
          const failed = await read('c', 'page', async () => { throw Error('offline'); })
            .catch(error => error.message);
          const retry = await read('c', 'navigation', fresh);
          return [paired, next, other, repeated, failed, retry];
        });
        assert.deepEqual(cases, [true, 2, 3, 4, 'offline', 5]);
      }
      await page.close();
    }
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
