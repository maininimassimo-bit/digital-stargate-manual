// Isolate viewer behavior from the laboratory PDF generator. No remote content.
const {chromium, firefox} = require('playwright');
const {execFileSync} = require('node:child_process');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {pathToFileURL} = require('node:url');
const native = require('./probe-bkl050-native-pdf.cjs');
const markup = '<html lang="it"><title>Prova locale LTE - Controllo</title><body>' +
  '<h1>Campioni di controllo</h1><table><caption>Misure sintetiche</caption>' +
  '<thead><tr><th scope="col">Serie</th><th scope="col">Valore</th></tr></thead>' +
  '<tbody><tr><th scope="row">Alfa</th><td>123</td></tr>' +
  '<tr><th scope="row">Beta</th><td>456</td></tr></tbody></table></body></html>';

const tags = String.raw`
from collections import Counter
import json, sys
from pypdf import PdfReader
root = PdfReader(sys.argv[1]).trailer['/Root']
counts = Counter()
def walk(item):
    if isinstance(item, list):
        for child in item:
            walk(child)
    elif hasattr(item, 'get_object'):
        obj = item.get_object()
        if isinstance(obj, dict):
            if '/S' in obj:
                counts[str(obj['/S'])] += 1
            walk(obj.get('/K'))
walk(root.get('/StructTreeRoot'))
print(json.dumps(counts))
`;

function roles(snapshot) {
  const values = {};
  for (const [,role] of snapshot.matchAll(/^\s*- (table|columnheader|rowheader|cell|row|heading)\b/gm))
    values[role] = (values[role] || 0) + 1;
  return values;
}

(async () => {
  const dir = fs.realpathSync(process.argv[2]);
  assert(path.relative(path.resolve(__dirname,'../..'),dir).startsWith('..'+path.sep));
  const folder = fs.mkdtempSync(path.join(dir,'reader-control-'));
  const chrome = await chromium.launch({channel:'chrome', args:['--force-renderer-accessibility','--lang=it']});
  try {
    const ff = await firefox.launch({firefoxUserPrefs:{'pdfjs.disabled':false}});
    try {
      const result = {chrome:chrome.version(), firefox:ff.version()};
      const page = await chrome.newPage();
      await page.setContent(markup);
      result.html = roles(await page.locator('body').ariaSnapshot());
      assert.equal(result.html.table,1);
      assert.equal(result.html.rowheader,2);
      assert.equal(result.html.columnheader,2);
      assert.equal(result.html.cell,2);
      const file = 'Controllo.pdf';
      for (const tagged of [true,false]) {
        const name = tagged ? 'tagged' : 'untagged';
        const sub = path.join(folder, name);
        fs.mkdirSync(sub);
        await page.pdf({path:path.join(sub,file), tagged});
      }
      await page.close();
      for (const name of ['tagged','untagged']) {
        const sub = path.join(folder,name);
        const pdf = path.join(sub,file);
        const structure = JSON.parse(execFileSync('python',['-c',tags,pdf],{encoding:'utf8'}));
        if (name === 'tagged') {
          assert.equal(structure['/Table'],1);
          assert.equal(structure['/TH'],4);
          assert.equal(structure['/TD'],2);
        } else assert.deepEqual(structure,{});
        const chromePDF = await native(chrome,sub,file,{pages:1},true);
        const reader = await ff.newPage();
        await reader.goto(pathToFileURL(pdf).href);
        const area = reader.locator('.page[data-page-number="1"]');
        await area.locator('.textLayer span').first().waitFor({state:'attached'});
        if (name === 'tagged') await area.locator('.structTree [role=table]').waitFor({state:'attached'});
        const snapshot = await area.ariaSnapshot();
        for (const token of ['Alfa','123','Beta','456']) {
          assert(snapshot.includes(token));
          assert(chromePDF.text[0].includes(token));
        }
        result[name] = {structure, chrome:chromePDF.roles, firefox:roles(snapshot)};
        await reader.close();
      }
      assert.equal(result.tagged.firefox.table,1);
      assert.equal(result.untagged.firefox.table || 0,0);
      console.log(JSON.stringify(result,null,2));
    } finally { await ff.close(); }
  } finally { await chrome.close(); }
})().catch(err => {console.error(err); process.exitCode=1;});
