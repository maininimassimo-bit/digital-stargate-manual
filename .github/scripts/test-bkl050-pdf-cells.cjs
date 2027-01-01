// Compare PDF.js role/name order with static HTML. No external requests.
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const {pathToFileURL} = require('node:url');
const {firefox} = require('playwright');
const source = require('../../docs/project/evidence/BKL-050-R5-READERS-2026-12-30.json');
const normalize = text => text.normalize('NFKC').replace(/\s/g, '');

const words = text => text.normalize('NFKC').replace(/\s+/g, ' ').trim();

function parse(snapshot, clean = normalize) {
  const tables = [];
  for (const line of snapshot.split('\n')) {
    const m = line.match(/^\s*- ['"]?(table|row|columnheader|rowheader|cell)\b(.*)$/);
    if (!m) continue;
    const [, role, rest] = m;
    if (role === 'table') tables.push([]);
    else if (role === 'row') tables.at(-1).push([]);
    else {
      const match = rest.trim().match(/^"(.*)"'?:?$/);
      assert(match, 'Expected a named PDF cell');
      tables.at(-1).at(-1).push([role, clean(match[1])]);
    }
  }
  return tables;
}

async function compare(browser, reader, dir, site, doc, candidate, strict) {
  const clean = strict ? words : normalize;
  const {file, pages, html} = doc;
  const article = fs.readFileSync(path.join(site, html.route, 'index.html'), 'utf8');
  const tables = await reader.evaluate(markup => {
    const root = new DOMParser().parseFromString(markup, 'text/html');
    return [...root.querySelectorAll('article table')].map(t => [...t.rows].map(r =>
      [...r.cells].map(c => [c.tagName === 'TD' ? 'cell' :
        ({row:'rowheader', col:'columnheader'})[c.scope], c.textContent,
        [...c.querySelectorAll('a[href]')].map(a => a.getAttribute('href'))])));
  }, article);
  assert.equal(tables.length, html.roles.table);
  const expected = [];
  let placeholders = 0, links = 0;
  for (const [i, table] of tables.entries()) {
    const rows = table.map((row, j) => row.map(([role, text, urls], k) => {
      assert(role);
      links += urls.length;
      if (file === 'collaudo-powerwalker-vevor.pdf' && [1,2].includes(i) && j > 0 && j <= (i === 1 ? 9 : 5) &&
          k > 0 && k <= (i === 1 ? 5 : 3) &&
          role === 'cell' && text === '' && !urls.length) {
        placeholders++;
        return [role, '\u2014'];
      }
      return [role, clean([text, ...urls].join(' '))];
    }));
    if (candidate && file === 'audit-v11.pdf' && i === 5) {
      assert.equal(rows.length, 9);
      for (const row of rows) [row[0], row[1]] = [row[1], row[0]];
    }
    if (file === 'profili.pdf') {
      assert.equal(rows.length, 82);
      for (let start=1; start<82; start+=27)
        expected.push([rows[0], ...rows.slice(start, start+27)]);
    } else expected.push(rows);
  }
  const page = await browser.newPage();
  const actual = [];
  try {
    await page.goto(pathToFileURL(candidate || path.join(dir, file)).href);
    await page.locator('.page').first().waitFor({state:'attached'});
    assert.equal(await page.locator('.page').count(), pages);
    for (let i=1; i<=pages; i++) {
      const area = page.locator('.page[data-page-number="'+i+'"]');
      await area.evaluate(el => el.scrollIntoView({block:'center'}));
      await area.locator('.structTree [role]').first().waitFor({state:'attached'});
      await area.locator('.textLayer span').first().waitFor({state:'attached'});
      if (file === 'continuita-ups-avvisi-sms.pdf' && i === 2)
        await area.locator('.annotationLayer a[href*="ollo.it"]').first().waitFor({state:'attached'});
      actual.push(...parse(await area.ariaSnapshot(), clean));
    }
  } finally { await page.close(); }
  assert.equal(actual.length, expected.length, file);
  const differences = [];
  const digest = require('node:crypto').createHash('sha256');
  const counts = {columnheader:0, rowheader:0, cell:0};
  for (const [i, table] of expected.entries()) {
    assert.equal(actual[i].length, table.length, file);
    for (const [j, row] of table.entries()) {
      const observed = actual[i][j];
      const compact = cells => cells.map(([role, text]) => [role, normalize(text)]);
      assert.deepEqual(compact(observed), compact(row), file+' table '+(i+1)+' row '+(j+1));
      if (strict) row.forEach(([role, html], k) => {
        const pdf = observed[k][1];
        if (pdf !== html) differences.push({table:i+1, row:j+1, column:k+1, role, html, pdf});
      });
      if (strict && j > 0) {
        const headers = row.filter(([role]) => role === 'rowheader');
        assert.equal(headers.length, 1);
        row.forEach(([role, text], k) => {
          if (role !== 'cell') return;
          const triple = [headers[0][1], table[0][k][1], text];
          digest.update(JSON.stringify(triple) + '\n');
        });
      }
      for (const [role] of row) counts[role]++;
    }
  }
  for (const [role, count] of Object.entries(counts)) assert.equal(doc.firefox[role], count);
  return {file, tables:actual.length, ...counts, placeholders, links, ...(strict ? {differences, expectedWords:digest.digest("hex")} : {})};
}

module.exports = {parse, normalize, words};
if (require.main === module) (async () => {
  const dir = path.resolve(process.argv[2]), site = path.resolve(process.argv[3]);
  const manifest = require('./bkl050-lab-inventory.cjs')(dir, true, !process.argv.includes('--r5'));
  const files = require('./bkl050-pdf-lab-inputs.cjs')();
  const strict = Boolean(process.env.DSG_UIA_LTE_R9) || process.argv.includes('--words');
  if (Object.keys(files).length) assert(!process.argv.includes('--r5'));
  const browser = await firefox.launch({firefoxUserPrefs:{'pdfjs.disabled':false}});
  try {
    const reader = await browser.newPage();
    await reader.route('**/*', route => route.abort());
    const results = [];
    const docs = [...source.results].sort((a,b) => a.file.localeCompare(b.file, 'en'));
    assert.deepEqual(docs.map(x=>x.file).sort(), Object.keys(manifest).sort());
    for (const doc of docs) results.push(await compare(browser, reader, dir, site, doc, files[doc.file]?.file, strict));
    assert.equal(results.reduce((n,x)=>n+x.placeholders,0),60);
    assert.equal(results.reduce((n,x)=>n+x.links,0),6);
    console.log(JSON.stringify({firefox:browser.version(),results},null,2));
    if (strict && results.some(r => r.differences.length)) process.exitCode = 1;
  } finally { await browser.close(); }
})().catch(err => {console.error(err); process.exitCode=1;});
