const {chromium}=require('playwright');
const fs=require('node:fs');
const path=require('node:path');
const base=process.env.DSG_TEST_BASE_URL;
const report=process.env.DSG_AX_REPORT,dir=process.env.DSG_AX_SPOT;
if(!['localhost','127.0.0.1'].includes(new URL(base).hostname)||!dir) throw Error('Local build, screening JSON and output directory required');
fs.mkdirSync(dir,{recursive:true});
(async()=>{
 const browser=await chromium.launch({channel:process.env.DSG_BROWSER_CHANNEL||undefined});
 try{
 for(const row of JSON.parse(fs.readFileSync(report)).filter(r=>r.case.startsWith('roadmap'))){
 const [,width,colorScheme]=row.case.split('-');
 const page=await browser.newPage({viewport:{width:+width,height:900},colorScheme,reducedMotion:'reduce'});

 await page.route('**/*',r=>new URL(r.request().url()).origin===new URL(base).origin?r.continue():r.abort());
 await page.goto(base+'roadmap/');
 await page.waitForSelector('.dsg-roadmap-milestone__placeholder');
 await page.addStyleTag({content:'* {scroll-behavior:auto!important;-webkit-text-fill-color:transparent!important;text-shadow:none!important}'});
 for(const [i,b] of row.below.entries()){
 const el=page.locator(b.selector);
 for(let n=0;n<2;n++){await el.evaluate(e=>e.scrollIntoView({block:'center'}));await page.waitForTimeout(300)}
 const info=await el.evaluate(e=>{
 const range=document.createRange();range.selectNodeContents(e);
 const rects=Array.from(range.getClientRects(),({x,y,width,height})=>[x,y,width,height]);
 const hits=rects.map(([x,y,w,h])=>e.contains(document.elementFromPoint(x+w/2,y+h/2)));
 return {rects,hits,color:getComputedStyle(e).color.match(/\d+/g).map(Number)};
 });
 const file=path.join(dir,row.case+'-'+i);
 await page.screenshot({path:file+'.png'});
 fs.writeFileSync(file+'.json',JSON.stringify({items:[{...info,sel:b.selector,threshold:b.threshold}],hits:info.hits}));
 }
 await page.close()
 }
 }finally{await browser.close()}
})()