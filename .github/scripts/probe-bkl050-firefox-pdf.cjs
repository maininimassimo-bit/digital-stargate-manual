// Compare PDF.js page snapshots with the independently verified PDF tags.
const {firefox} = require('playwright');
const {pathToFileURL} = require('node:url');
const path = require('node:path');
const assert = require('node:assert/strict');
const ups=process.argv.includes('--ups');
const baseline = ups?{results:require('../../docs/project/evidence/BKL-050-UPS-REV3-2026-12-22.json').reading}:require('../../docs/project/evidence/BKL-050-PDF-READING-2026-12-19.json');

const htmlBaseline = require('../../docs/project/evidence/BKL-050-NATIVE-PDF-2026-12-19.json');
async function compareHTML(browser, file) {
  const page = await browser.newPage();
  const base = 'https://maininimassimo-bit.github.io/digital-stargate-manual/';
  const expected=baseline.results.find(row=>row.document===file);
  const html=ups?{route:'operations/'+path.basename(file,'.pdf')+'/',roles:{
    table:expected.tables,rowheader:expected.scopes['/Row'],columnheader:expected.scopes['/Column']
  }}:htmlBaseline.results.find(row=>row.file===file).html;
  try {
    await page.route('**/*',r=>r.request().url().startsWith(base) ? r.continue() : r.abort());
    const response = await page.goto(base+html.route,{waitUntil:'domcontentloaded'});
    assert.equal(response.status(),200);
    const article = page.locator('article').first();
    await require('./bkl050-open-table-details.cjs')(page);
    await article.locator('table').first().waitFor();
    const snapshot = await article.ariaSnapshot();
    const counts = {table:0, rowheader:0, columnheader:0};
    for (const [,role] of snapshot.matchAll(/^\s*- ['"]?(table|columnheader|rowheader)\b/gm)) counts[role]++;
    for (const key of Object.keys(counts)) assert.equal(counts[key], html.roles[key] || 0, file+' '+key);
    return counts;
  } finally {await page.close();}
}

async function inspect(browser, dir, expected, readText = false) {
  const page = await browser.newPage();
  const dom = {row:0,cell:0,rowheader:0,columnheader:0,table:0,anchors:0,focusable:0};
  const layers = [], levels = [], roles = {}, footers = [], emptyHeadings = [];
  try {
    await page.goto(pathToFileURL(path.resolve(dir,expected.document)).href);
    await page.locator('.page').first().waitFor({state:'attached'});
    assert.equal(await page.locator('.page').count(), expected.pages);
    for (let i=1; i<=expected.pages; i++) {
      const area = page.locator('.page[data-page-number="'+i+'"]');
      await area.evaluate(el=>el.scrollIntoView({block:'center'}));
      await area.locator('.structTree [role]').first().waitFor({state:'attached'});
      await area.locator('.textLayer span').first().waitFor({state:'attached'});
      const counts = await area.evaluate(el=>{
        const count = role=>el.querySelectorAll('.structTree [role="'+role+'"]').length;
        const anchors = [...el.querySelectorAll('.annotationLayer a[href]')];
        return {row:count('row'),cell:count('cell'),rowheader:count('rowheader'),columnheader:count('columnheader'),table:count('table'),
          anchors:anchors.length,focusable:anchors.filter(a=>{
            a.focus({preventScroll:true});
            return a.tabIndex >= 0 && a.ownerDocument.activeElement === a;
          }).length};
      });
      for (const key of Object.keys(dom)) dom[key] += counts[key];
      const text = await area.ariaSnapshot();
      if (readText) layers.push(await area.locator('.textLayer').textContent());
      assert(text.includes('region') && text.length > 30, expected.document+' page '+i);
      if (text.includes('Pagina '+i+' di '+expected.pages)) footers.push(i);
      for (const [,role,rest] of text.matchAll(/^\s*- ['"]?(heading|table|rowheader|columnheader|cell|link|row)\b(.*)$/gm)) {
        roles[role] = (roles[role] || 0) + 1;
        if (role === 'heading') {
          levels.push(Number(rest.match(/\[level=(\d+)\]/)?.[1] || 0));
          if (!rest.includes('"')) emptyHeadings.push(i);
        }
      }
    }
    for (const role of ['row','cell','rowheader','columnheader','table']) assert.equal(dom[role],roles[role] || 0);
    if (readText) return {roles, text:layers};
    assert.equal(dom.columnheader + dom.rowheader, expected.scopes['/Row'] + expected.scopes['/Column']);
    assert.equal(dom.anchors, expected.links, expected.document);
    return {dom,file:expected.document,pages:expected.pages,roles,levels,emptyHeadings,footers,
      exactLevels:JSON.stringify(levels) === JSON.stringify(expected.headings),
      expectedLinks:expected.links,expectedHeaders:expected.scopes};
  } finally {await page.close();}
}

module.exports = inspect;
if (require.main === module) (async()=>{
  const browser = await firefox.launch({firefoxUserPrefs:{'pdfjs.disabled':false}});
  try {
    const results=[];
    for (const expected of baseline.results) {
      const row = await inspect(browser,process.argv[2],expected);
      console.error(row.file,JSON.stringify(row.roles),row.exactLevels);
      row.html = await compareHTML(browser,row.file);
      results.push(row);
    }
    console.log(JSON.stringify({version:browser.version(),results}));
  } finally {await browser.close();}
})();
