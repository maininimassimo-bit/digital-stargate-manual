// Read only Chrome's isolated native accessibility dump for laboratory PDFs.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {pathToFileURL} = require('node:url');
const {chromium} = require('playwright');

const ups=process.argv.includes('--ups');
async function inspect(browser, dir, file, expected, readText = false) {
  const page = await browser.newPage();
  const panel = await browser.newPage();
  try {
    await page.goto(pathToFileURL(path.resolve(dir, file)).href);
    const title = 'Prova locale ' + (/^\d/.test(file) ? '' : (ups || expected.ups)?'UPS ':'LTE ') + '- ' + path.basename(file, '.pdf');
    await page.waitForTimeout(1500);
    for (let attempt = 0; attempt < 12; attempt++) {
      await panel.goto('chrome://accessibility/');
      const row = panel.locator('[id^="browser_"].row').filter({hasText:title});
      if (await row.count() === 1) {
        await row.locator('button').first().click();
        await panel.waitForTimeout(600);
        const dump = await panel.locator('body').innerText();
        const root = dump.indexOf(' pdfRoot ');
        if (root >= 0) {
          const tree = dump.slice(root).split(/\n\+*id=\d+ /)[0];
          const roles = {};
          for (const [,role] of tree.matchAll(/^\+*id=-\d+ (\w+)/gm)) roles[role] = (roles[role] || 0) + 1;
          const levels = [...tree.matchAll(/id=-\d+ heading <h(\d)>/g)].map(m=>Number(m[1]));
          const labels = [...tree.matchAll(/(?:^|staticText name=)\s*Pagina (\d+) di (\d+) child_ids=/gm)].map(m=>[+m[1],+m[2]]);
          if (roles.region === expected.pages && roles.staticText && tree.includes('restriction=readonly')) {
            if (readText) {
              const pages = tree.split(/^\+*id=-\d+ region name=Pagina \d+ /gm).slice(1);
              assert.equal(pages.length, expected.pages);
              const text = pages.map(block => [...block.matchAll(/staticText name=(.*?) child_ids=/gs)]
                .map(m => m[1]).join(''));
              return {roles, text};
            }
            return {file, roles, levels, labels, expectedHeadings:expected.headings, expectedLinks:expected.links,
              expectedHeaders:expected.scopes['/Row'] + expected.scopes['/Column']};
          }
        }
      }
      await panel.waitForTimeout(800);
    }
    throw Error('Incomplete native tree for '+file);
  } finally { await panel.close(); await page.close(); }
}

async function alternative(browser, file, isUps = ups) {
  const name = path.basename(file, '.pdf');
  const route = isUps?'operations/'+name+'/':/^\d/.test(name)
    ? 'session-reports/' + name.slice(0,4) + '/' + name.slice(5,7) + '/' + name + '/report-sessione/'
    : 'operations/lte-manciano-2026-12-17/' + name + '/';
  const base = 'https://maininimassimo-bit.github.io/digital-stargate-manual/';
  const page = await browser.newPage();
  try {
    await page.route('**/*', r => r.request().url().startsWith(base) ? r.continue() : r.abort());
    const response = await page.goto(base + route, {waitUntil:'domcontentloaded'});
    assert.equal(response.status(), 200);
    const opened=await require('./bkl050-open-table-details.cjs')(page);
    await page.locator('article table').first().waitFor();
    const client = await page.context().newCDPSession(page);
    const {nodes} = await client.send('Accessibility.getFullAXTree');
    const index = new Map(nodes.map(n=>[n.nodeId,n]));
    const roles = {};
    const levels = [];
    function visit(node) {
      if (!node.ignored) {
        const role = node.role.value;
        if (['table','columnheader','rowheader','heading','link','cell'].includes(role))
          roles[role] = (roles[role] || 0) + 1;
        if (role === 'heading') levels.push(node.properties.find(p=>p.name==='level')?.value.value);
      }
      for (const id of node.childIds || []) visit(index.get(id));
    }
    visit(nodes.find(n=>n.role.value === 'article'));
    assert(roles.table && roles.columnheader && levels.includes(1), route);
    if (name === 'profili') assert.equal(roles.table, 19);
    if (name === 'audit-v11') {
      const actions = page.locator('article table').nth(5).locator('tbody th[scope="row"]');
      // Chrome exposes CSS text-transform in the accessible name.
      const labels = await actions.allInnerTexts();
      assert.equal(new Set(labels).size, 8);
      assert.equal(labels.length, 8);
      const exposed = nodes.filter(n => !n.ignored && n.role.value === 'rowheader').map(n => n.name?.value);
      const clean = text => text.replace(/\s+/g, ' ').trim();
      for (const label of labels) {
        assert(clean(label) && !/^P\d+$/.test(clean(label)));
        assert.equal(exposed.filter(name => name && clean(name) === clean(label)).length, 1);
      }
    }
    return {route,roles,levels,opened};
  } finally {await page.close();}
}

module.exports = inspect;
module.exports.alternative = alternative;
if (require.main === module) (async()=>{
  const baseline = ups?require('../../docs/project/evidence/BKL-050-UPS-REV3-2026-12-22.json').reading:require('../../docs/project/evidence/BKL-050-PDF-READING-2026-12-19.json').results;
  const dir = process.argv[2];
  assert.deepEqual(fs.readdirSync(dir).filter(f=>f.endsWith('.pdf')).sort(),baseline.map(r=>r.document).sort());
  const browser = await chromium.launch({channel:'chrome', args:['--force-renderer-accessibility','--lang=it']});
  try {
    const results=[];
    for (const row of baseline) {
      const result = await inspect(browser, dir, row.document, row);
      result.html = await alternative(browser,row.document);
      results.push(result);
      console.error(row.document, result.roles.region, result.labels.length);
    }
    console.log(JSON.stringify({version:browser.version(),results}));
  } finally {await browser.close();}
})();
