// PDF.js keyboard traversal on local LTE or UPS prototypes or the original PDFs. Never activate links.
const {firefox} = require('playwright');
const {pathToFileURL} = require('node:url');
const path = require('node:path');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const ups=process.argv.includes('--ups');
const originals=process.argv.includes('--originals');
function inventory(){
  // Use PDF annotations as the reference independently of Firefox rendering.
  const rows=JSON.parse(require('node:child_process').execFileSync('python',['-c',`
import json
from pathlib import Path
from pypdf import PdfReader
rows=[]
for file in sorted(Path('docs').rglob('*.pdf')):
    reader=PdfReader(file)
    links=[]
    for n,page in enumerate(reader.pages,1):
        for ref in page['/Annots'] if '/Annots' in page else []:
            item=ref.get_object()
            if item['/Subtype']=='/Link':
                links.append([item['/A']['/URI'],n])
    rows.append(dict(file=file.as_posix(),expectedLinks=len(links),expected=links))
print(json.dumps(rows))
`],{encoding:'utf8'}));
  assert.equal(rows.length,33,'Review changed PDF inventory');
  assert.deepEqual(rows.filter(x=>x.expectedLinks).map(x=>x.expectedLinks),[2,9,14,31,13]);
  return {results:rows};
}
const baseline=originals?inventory():ups?{results:require('../../docs/project/evidence/BKL-050-UPS-REV3-2026-12-22.json').reading
  .map(row=>({file:row.document,expectedLinks:row.links}))}:require('../../docs/project/evidence/BKL-050-FIREFOX-PDF-2026-12-19.json');
const [dir, source] = process.argv.slice(2);

async function inspect(browser, {file, expectedLinks, expected:originalLinks}) {
  const page = await browser.newPage({viewport:{width:1280,height:720}});
  const url = pathToFileURL(path.resolve(originals?'.':dir,file)).href;
  const expected = originalLinks || JSON.parse(fs.readFileSync(path.resolve(source,path.basename(file,'.pdf')+'.json'),'utf8'));
  if(ups && file==='continuita-ups-avvisi-sms.pdf' && expected.at(-1)?.[0].endsWith('/assets/DSG-Verbale-SMS.txt')){
    expectedLinks++; // Retain the original Rev 3.1 baseline for older prototypes.
  }
  assert.equal(expected.length,expectedLinks);
  const start = originals||ups||file === 'profili.pdf' ? 'Home' : 'End';
  const visits = [];
  try {
    await page.route(/^https?:/,route=>route.abort());
    await page.goto(url);
    if(!originals)await page.locator('.page .structTree [role]').first().waitFor({state:'attached'});
    if(originals){
      for(const n of new Set(expected.map(x=>x[1]))){
        const area=page.locator('.page[data-page-number="'+n+'"]');
        await area.scrollIntoViewIfNeeded();
        await area.locator('.annotationLayer a[href]').first().waitFor({state:'attached'});
      }
    }else if(ups){
      for(const area of await page.locator('.page').all()){
        await area.evaluate(el=>el.scrollIntoView({block:'center'}));
        await area.locator('.structTree [role]').first().waitFor({state:'attached'});
      }
    }
    await page.keyboard.press(start);
    await page.waitForFunction(count=>document.querySelectorAll('.annotationLayer a[href]').length===count,expectedLinks);
    for (const direction of ['Tab','Shift+Tab']) {
      const reverse = direction !== 'Tab';
      const order = reverse ? [...expected].reverse().slice(1) : expected;
      const ids = [], clipped = [], partial = [], obscured = [];
      let keys=0;
      while (ids.length < order.length && keys < expectedLinks*3+30) {
        await page.keyboard.press(direction);
        keys++;
        const entry = await page.evaluate(async()=>{
          await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));
          const el=document.activeElement;
          if (!el.matches('.annotationLayer a[href]')) return null;
          const measure=()=>{
            const box=el.getBoundingClientRect();
            const view=document.querySelector('#viewerContainer').getBoundingClientRect();
            const visible=box.bottom>view.top && box.top<view.bottom && box.right>view.left && box.left<view.right;
            const full=box.top>=view.top && box.bottom<=view.bottom && box.left>=view.left && box.right<=view.right;
            const hit=document.elementFromPoint(box.x+box.width/2,box.y+box.height/2);
            const outsidePx=Math.max(0,view.top-box.top,box.bottom-view.bottom,view.left-box.left,box.right-view.right);
            return {id:el.id,href:el.href,visible,full,center:el.contains(hit),page:Number(el.closest('.page').dataset.pageNumber),outsidePx};
          };
          const first=measure();
          if(first.full && first.center)return first;
          await new Promise(resolve=>setTimeout(resolve,500));
          if(document.activeElement!==el)throw Error('Focus moved during visibility check');
          return measure();
        });
        if (!entry) continue;
        assert(entry.id && !ids.includes(entry.id),file+' duplicate focus');
        assert.equal(entry.href,new URL(order[ids.length][0]).href,file+' '+direction+' '+ids.length);
        if(originals)assert.equal(entry.page,order[ids.length][1]);
        ids.push(entry.id);
        if(!entry.full)partial.push({position:ids.length,page:entry.page,outsidePx:entry.outsidePx});
        if(!entry.center)obscured.push(ids.length);
        if (!entry.visible) clipped.push(ids.length);
      }
      assert.equal(ids.length,order.length,file+' '+direction);
      if (reverse) assert.deepEqual(ids,visits[0].ids.slice(0,-1).reverse());
      assert.deepEqual(clipped,[],file+direction);
      visits.push({direction,keys,ids,clipped,partial,obscured});
    }
    // Return to the final link, then check whether Tab moves beyond it.
    for (let keys=0; keys<expectedLinks*3+30; keys++) {
      if (await page.evaluate(()=>document.activeElement.id)===visits[0].ids.at(-1)) break;
      await page.keyboard.press('Tab');
    }
    const last = visits[0].ids.at(-1);
    assert.equal(await page.evaluate(()=>document.activeElement.id),last);
    let unchanged=0;
    for (let i=0;i<6;i++) {
      await page.keyboard.press('Tab');
      if (!await page.evaluate(id=>document.hasFocus() && document.activeElement.id===id,last)) break;
      unchanged++;
    }
    await page.keyboard.press('Control+Alt+g');
    const shortcutTarget = await page.evaluate(()=>document.activeElement.id);
    assert.equal(shortcutTarget,'pageNumber');
    assert.equal(page.url(),url);
    return {file,start,unchanged,shortcutTarget,visits:visits.map(({direction,keys,ids,clipped,partial,obscured})=>({direction,keys,links:ids.length,clipped,partial,obscured}))};
  } finally {await page.close();}
}

(async()=>{
  const headed = process.env.DSG_PDF_HEADED === '1';
  const browser = await firefox.launch({headless:!headed,firefoxUserPrefs:{'pdfjs.disabled':false}});
  try {
    const control = await browser.newPage();
    await control.setContent('<a id="first" href="#first">First</a><a id="last" href="#last">Last</a>');
    await control.keyboard.press('Tab');
    await control.keyboard.press('Tab');
    assert.equal(await control.evaluate(()=>document.activeElement.id),'last');
    let controlUnchanged=0;
    for (let i=0;i<6;i++) {
      await control.keyboard.press('Tab');
      if (!await control.evaluate(()=>document.hasFocus() && document.activeElement.id==='last')) break;
      controlUnchanged++;
    }
    await control.close();
    const results=[];
    for (const row of baseline.results.filter(row=>row.expectedLinks)) {
      const result = await inspect(browser,row);
      console.error(JSON.stringify(result));
      results.push(result);
    }
    assert.equal(results.length,originals?5:ups?2:4);
    console.log(JSON.stringify({version:browser.version(),headed,controlUnchanged,results}));
  } finally {await browser.close();}
})();
