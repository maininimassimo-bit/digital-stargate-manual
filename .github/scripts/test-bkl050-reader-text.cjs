// Local PDF candidates only. Compare character order, retaining control characters.
const {chromium, firefox} = require('playwright');
const assert = require('node:assert/strict');
const path = require('node:path');
const fs = require('node:fs');
const {execFileSync} = require('node:child_process');
const native = require('./probe-bkl050-native-pdf.cjs');
const pdfjs = require('./probe-bkl050-firefox-pdf.cjs');
const manifest = require('../../docs/project/evidence/BKL-050-PDF-READERS-2026-12-24.json').documents;
const dir = fs.realpathSync(process.argv[2]);
assert(path.relative(path.resolve(__dirname,'../..'),dir).startsWith('..'+path.sep));
const files = Object.keys(manifest).sort();
assert.deepEqual(fs.readdirSync(dir).filter(n => n.endsWith('.pdf')).sort(), files);
const normalize = s => s.normalize('NFKC').replace(/\s/g,'');
const extract = 'from pypdf import PdfReader; import json,sys; print(json.dumps([p.extract_text() for p in PdfReader(sys.argv[1]).pages]))';
(async()=>{
  const results = [];
  const chrome = await chromium.launch({channel:'chrome', args:['--force-renderer-accessibility','--lang=it']});
  try {
    const ff = await firefox.launch({firefoxUserPrefs:{'pdfjs.disabled':false}});
    try {
      for (const file of files) {
        const input = path.join(dir,file);
        assert(!fs.lstatSync(input).isSymbolicLink());
        const ref = JSON.parse(execFileSync('python',['-c',extract,input],{encoding:'utf8'})).map(normalize);
        assert.equal(ref.length, manifest[file].pages);
        const expected = {document:file, pages:ref.length, ups:/^(collaudo-|continuita-)/.test(file)};
        const c = await native(chrome,dir,file,expected,true);
        const f = await pdfjs(ff,dir,expected,true);
        for (const [i,text] of ref.entries()) {
          assert(text.length);
          for (const [reader, data] of [['Chrome',c], ['Firefox',f]]) {
            assert(normalize(data.text[i])===text, file+' page '+(i+1)+' '+reader);
          }
        }
        results.push({file,pages:ref.length,characters:ref.join('').length,chrome:c.roles,firefox:f.roles});
      }
      console.log(JSON.stringify({chrome:chrome.version(),firefox:ff.version(),results},null,2));
    } finally {await ff.close();}
  } finally {await chrome.close();}
})().catch(err=>{console.error(err);process.exitCode=1;});
