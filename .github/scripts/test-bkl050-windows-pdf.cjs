const {firefox}=require('playwright');
const {execFileSync}=require('node:child_process');
const path=require('node:path');
const assert=require('node:assert/strict');
const {pathToFileURL}=require('node:url');
const docs=require('../../docs/project/evidence/BKL-050-R6-CELLS-2026-12-30.json').results;
assert(/^DSG_BKL050_[0-9a-f]{32}$/.test(process.env.DSG_UIA_DESKTOP||''));
const {parse,normalize}=require('./test-bkl050-pdf-cells.cjs');
const {randomUUID,createHash}=require('node:crypto');
const site=path.resolve(process.env.DSG_UIA_SITE);
const manifest=require('./bkl050-lab-inventory.cjs')(site,true,true);
assert.deepEqual(docs.map(x=>x.file).sort(),Object.keys(manifest).sort());

const r8=process.env.DSG_UIA_AUDIT_R8;
assert(!(r8 && process.env.DSG_UIA_AUDIT_R7),'Choose one audit candidate');
const candidate=r8||process.env.DSG_UIA_AUDIT_R7;
const candidateHash=r8?'959ccc021513faeeac3026ad5c4672d2fd9fb51ef249d5ce264ce284343708d6':
  '66b2248c076f70f461bc28e795f5e3b28ded0a7d722c4d23ff0752c906dcef09';
if(candidate){
  const bytes=require('node:fs').readFileSync(candidate);
  assert.equal(createHash('sha256').update(bytes).digest('hex'),candidateHash);
}

async function compare(browser,entry){
  const page=await browser.newPage({offline:true});
  const digest=createHash('sha256');
  const issues=[];
  let tables=0,cells=0,priorityNames=0;
  try{
    const input=candidate&&entry.file==='audit-v11.pdf'?candidate:path.resolve(site,entry.file);
    await page.goto(pathToFileURL(input).href);
    const pages=page.locator('.page[data-page-number]');
    await pages.first().waitFor({state:'attached'});
    const count=await pages.count();
    for(let i=0;i<count;i++){
      const area=pages.nth(i);
      await area.evaluate(el=>el.scrollIntoView({block:'center'}));
      await area.locator('.structTree [role]').first().waitFor({state:'attached'});
      await area.locator('.textLayer span').first().waitFor({state:'attached'});
      await page.waitForTimeout(500);
      const snapshot=await area.ariaSnapshot();
      const checkPriority=r8 && entry.file==='audit-v11.pdf' && i===3;
      if(checkPriority)assert(snapshot.includes('columnheader "Priorità"'));
      const expected=parse(snapshot);
      assert.equal(expected.length,await area.locator('.structTree [role=table]').count());
      if(!expected.length)continue;
      const marker='BKL050-'+randomUUID();
      await page.evaluate(m=>document.title=m,marker);
      const offsets=expected.map(t=>{
        assert(t.length>1&&t[0].every(c=>c[0]==='columnheader'));
        const pos=t[1].findIndex(c=>c[0]==='rowheader');
        assert(pos>=0);
        return pos;
      });
      const first=await area.evaluate(el=>[...document.querySelectorAll('.structTree [role=table]')]
        .indexOf(el.querySelector('.structTree [role=table]')));
      assert(first>=0);
      const actual=JSON.parse(execFileSync('powershell.exe',['-NoProfile','-NonInteractive','-File',
        path.join(__dirname,'bkl050-windows-tables.ps1'),marker,offsets.join(','),String(first)],
        {timeout:300000,maxBuffer:8000000,encoding:'utf8'}));
      assert.equal(actual.length,expected.length);
      for(const [j,t] of expected.entries()){
        const grid=actual[j],pos=offsets[j];
        assert.equal(grid.height,t.length);
        assert.equal(grid.width,t[0].length);
        let k=0;
        for(const row of t.slice(1)){
          assert.equal(row.length,grid.width);
          assert.equal(row[pos][0],'rowheader');
          for(const [c,cell] of row.entries()){
            if(c===pos)continue;
            assert.equal(cell[0],'cell');
            const item=grid.cells[k++];
            if(!item.rowMatch||!item.columnMatch){
              issues.push({page:i+1,table:tables+1,row:Math.floor((k-1)/(grid.width-1))+1,column:c+1,
                rowCount:item.rowCount,columnCount:item.columnCount,rowMatch:item.rowMatch,columnMatch:item.columnMatch});
            }
            if(checkPriority && tables===5 && c===1){
              assert.equal(item.column,'Priorità');
              priorityNames++;
            }
            const triple=[item.row,item.column,item.value].map(normalize);
            assert.deepEqual(triple,[row[pos][1],t[0][c][1],cell[1]]);
            digest.update(JSON.stringify(triple)+'\n');
          }
        }
        assert.equal(k,grid.cells.length);
        cells+=k;
        tables++;
      }
    }
    assert.equal(tables,entry.tables);
    assert.equal(cells,entry.cell);
    if(r8 && entry.file==='audit-v11.pdf')assert.equal(priorityNames,8);
    return {file:entry.file,pages:count,tables,cells,issues,priorityNames,sha256:digest.digest('hex')};
  }finally{await page.close()}
}
(async()=>{
  const browser=await firefox.launch({headless:false,firefoxUserPrefs:{'accessibility.force_disabled':-1,'pdfjs.disabled':false}});
  try{
    const results=[];
    for(const entry of docs){
      console.error(entry.file);
      results.push(await compare(browser,entry));
    }
    console.log(JSON.stringify({version:browser.version(),audit:candidate?candidateHash:manifest['audit-v11.pdf'].sha256,results}));
    if(results.some(r=>r.issues.length))process.exitCode=1;
  }finally{await browser.close()}
})().catch(err=>{console.error(err.stack.slice(0,800));process.exitCode=1});
