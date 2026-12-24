const {firefox}=require('playwright');
const assert=require('node:assert/strict');
const {pathToFileURL}=require('node:url');
const path=require('node:path');
(async()=>{
 const browser=await firefox.launch({firefoxUserPrefs:{'pdfjs.disabled':false}});
 try{
  for(const id of ['2026-07-14_2026-07-15','2026-07-15_2026-07-16','2026-07-16_2026-07-17']){
   const page=await browser.newPage({viewport:{width:1280,height:720}});
   await page.route(/^https?:/,r=>r.abort());
   const url=pathToFileURL(path.resolve(process.argv[2],id+'.pdf')).href;
   await page.goto(url);
   const link=page.locator('.page[data-page-number="1"] .annotationLayer a[href]');
   await link.waitFor({state:'attached'});
   assert.equal(await link.count(),1);
   assert.equal(await link.getAttribute('href'),'https://maininimassimo-bit.github.io/digital-stargate-manual/project/BKL-050-DYNAMIC-DATA-ASSESSMENT-2026-12-17/#q3-raw-01-sessioni-di-luglio');
   let count=0;
   while(count<34 && !await link.evaluate(el=>document.activeElement===el)){
    await page.keyboard.press('Tab');
    count++;
   }
   await page.waitForTimeout(500);
   assert(await link.evaluate(el=>{
    const b=el.getBoundingClientRect(),v=document.querySelector('#viewerContainer').getBoundingClientRect();
    return document.activeElement===el && b.top>=v.top && b.bottom<=v.bottom && b.left>=v.left && b.right<=v.right &&
      el.contains(document.elementFromPoint(b.x+b.width/2,b.y+b.height/2));
   }));
   assert.equal(page.url(),url);
   console.log(id,browser.version(),count,'PASS');
   await page.close();
  }
 }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
