// Local Firefox PDF.js checks only. No link activation or screen reader simulation.
const assert = require('node:assert/strict');
const path = require('node:path');
const fs = require('node:fs');
const { createHash } = require('node:crypto');
const { pathToFileURL } = require('node:url');
const { firefox } = require('playwright');
const inspect = require('./probe-bkl050-firefox-pdf.cjs');
const evidence = require('../../docs/project/evidence/BKL-050-PDF-GROUPS-2026-12-27.json');

async function suppliers(browser, file) {
  const page = await browser.newPage();
  try {
    await page.goto(pathToFileURL(file).href);
    const area = page.locator('.page[data-page-number="2"]');
    await area.waitFor({ state: 'attached' });
    const zoom = page.locator('#scaleSelect');
    for (const scale of ['0.75', '1', '1.25', '1.5', '2']) {
      await zoom.selectOption(scale);
      await area.scrollIntoViewIfNeeded();
      await area.locator('.structTree [role=rowheader]').first().waitFor({ state: 'attached' });
      await area.locator('.annotationLayer a[href*="ollo.it"]').first().waitFor({ state: 'attached' });
      await page.waitForTimeout(500);
      assert.equal(await zoom.inputValue(), scale);
      const lines = (await area.ariaSnapshot()).split('\n').map(line => line.trim());
      assert.equal(lines.filter(line => line.startsWith('- /url:')).length, 3);
      for (const [label, domain] of [['Octo24', 'www.octo24.com'], ['Ollo Store', 'www.ollo.it']]) {
        const headers = lines.filter(line => line.startsWith('- rowheader "' + label));
        assert.equal(headers.length, 1, label + ' at ' + scale);
        assert.ok(headers[0].includes('https://' + domain + '/'), label + ' at ' + scale);
        assert.equal(headers[0].split('https://').length, 2);
      }
      assert.ok(lines.includes('- cell "281,93 \u20ac"'), 'Octo24 price at ' + scale);
    }
  } finally {
    await page.close();
  }
}

(async () => {
  const dir = path.resolve(process.argv[2]);
  const entries = Object.entries(evidence.documents);
  if (process.argv.includes('--r5')) {
    // Only the archived SMS revision changes. Its table roles must remain identical.
    evidence.documents['continuita-ups-avvisi-sms.pdf'].sha256 =
      '9b31fb40eb72a756042f4739a74203f21b547bd7e060697d108595dd4b90edd4';
  }
  assert.equal(entries.length, 33);
  for (const [name, expected] of entries) {
    const bytes = fs.readFileSync(path.join(dir, name));
    assert.equal(createHash('sha256').update(bytes).digest('hex'), expected.sha256, name);
  }
  const browser = await firefox.launch({ firefoxUserPrefs: { 'pdfjs.disabled': false } });
  try {
    await suppliers(browser, path.join(dir, 'continuita-ups-avvisi-sms.pdf'));
    for (const [document, expected] of entries) {
      const row = await inspect(browser, dir, { document, pages: expected.pages }, true);
      for (const [role, count] of Object.entries(expected.roles)) {
        assert.equal(row.roles[role] || 0, count, document + ' ' + role);
      }
      console.log(document, 'PASS');
    }
    console.log(browser.version(), '33 PDFs and five zoom settings passed');
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
