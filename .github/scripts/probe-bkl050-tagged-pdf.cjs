const { chromium } = require('playwright');
const path = require('node:path');
const assert = require('node:assert/strict');

(async () => {
  const output = path.resolve(process.argv[2]);
  const browser = await chromium.launch({
    headless: true,
    ...(process.env.DSG_BROWSER_CHANNEL ? { channel: process.env.DSG_BROWSER_CHANNEL } : {}),
  });
  try {
    const page = await browser.newPage();
    await page.route('**/*', route => route.abort());
    await page.setContent(`<!doctype html><html lang="it-IT"><head><meta charset="utf-8">
      <title>Digital StarGate - Test sintetico PDF</title></head><body><main>
      <h1>Report sintetico sessione</h1><p>Stato: TEST</p>
      <table><thead><tr><th scope="col">KPI</th><th scope="col">Valore</th></tr></thead>
      <tbody><tr><th scope="row">Pose LIGHT completate</th><td>2</td></tr>
      <tr><th scope="row">RMS totale</th><td>0.5 arcsec</td></tr></tbody></table>
      <h2>Note metodologiche</h2><p>Fixture sintetica, nessun dato operativo.</p></main></body></html>`);
    for (const tagged of [false, true]) {
      const file = path.join(output, `bkl050-tagged-probe-${tagged}.pdf`);
      const pdf = await page.pdf({ path: file, format: 'A4', tagged });
      assert(pdf.length > 0);
    }
    console.log(`Generated control and tagged synthetic PDF with Chromium ${browser.version()}`);
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
