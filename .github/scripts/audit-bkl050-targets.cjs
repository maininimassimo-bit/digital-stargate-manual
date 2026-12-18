const fs = require('node:fs');
const playwright = require('playwright');
const base = process.env.DSG_TEST_BASE_URL;
const engine = process.env.DSG_ENGINE || 'chromium';

function measure(scope) {
  const selector='a[href],button,input:not([type=hidden]),select,textarea,summary,label[for],[role=button],[role=link],[role=tab]';
  const all=Array.from(document.querySelectorAll(scope+' :is('+selector+')'));
  const targets=[];
  for(const el of all) {
    if(el.matches(':disabled,[aria-disabled=true]') || el.closest('[inert]') ||
      (el.tagName==='LABEL' && !el.control)) continue;
    if (!el.checkVisibility({opacityProperty:true,visibilityProperty:true})) continue;
    if (el.closest('details:not([open])') && !el.matches('details:not([open]) > summary')) continue;
    const css=getComputedStyle(el), r=el.getBoundingClientRect();
    if(css.visibility!=='visible'||css.pointerEvents==='none'||r.width<=0||r.height<=0||
       r.right<=0||r.left>=innerWidth||r.bottom<=0) continue;
    targets.push({el,r,small:r.width<24||r.height<24,x:r.left+r.width/2,y:r.top+r.height/2});
  }
  const describe=t=>[t.el.localName,t.el.className.toString().slice(0,70),
    (t.el.getAttribute('aria-label')||t.el.innerText||t.el.id||'').trim().slice(0,32),
    ...[t.r.x,t.r.y,t.r.width,t.r.height].map(Math.round)];
  const review=[];
  for(const a of targets.filter(t=>t.small)) {
    for(const b of targets) {
      if(a===b||a.el.control===b.el||b.el.control===a.el||a.el.contains(b.el)||b.el.contains(a.el))continue;
      const dx=Math.max(0,b.r.left-a.x,a.x-b.r.right),dy=Math.max(0,b.r.top-a.y,a.y-b.r.bottom);
      if(Math.hypot(dx,dy)<12 || (b.small && Math.hypot(a.x-b.x,a.y-b.y)<24)) {
        review.push({a:describe(a),b:describe(b)});
        break;
      }
    }
  }
  return {total:targets.length,small:targets.filter(t=>t.small).length,review};
}

(async()=>{
  const browser=await playwright[engine].launch({channel:process.env.DSG_BROWSER_CHANNEL||undefined});
  const rows=[];
  try {
    for(const width of [320,390,1440]) {
      const page=await browser.newPage({viewport:{width,height:800},hasTouch:width<1000,reducedMotion:'reduce'});
      await page.route('**/*',r=>new URL(r.request().url()).origin===new URL(base).origin?r.continue():r.abort());
      for(const path of ['','documentation/','status/','roadmap/','analytics/','portal-map/','session-comparison/']) {
        await page.goto(base+path,{waitUntil:'domcontentloaded'});
        await page.waitForFunction(()=>document.querySelector('link[data-dsg-enterprise-navigation]')?.sheet!=null);
        if(path==='documentation/')await page.waitForFunction(()=>window.DSGEnterpriseSearch?.getResults().length>0);
        if(path==='roadmap/')await page.waitForSelector('[data-roadmap-waves] details',{state:'attached'});
        await page.waitForTimeout(500);
        const capture=async (state,scope)=>{
          const data=await page.evaluate(measure,scope);
          console.log(width,path||'/',state,data.total,data.small,data.review.length);
          rows.push({width,path,state,...data});
        };
        await capture('content','.md-content');
        if(path==='portal-map/') {
          await page.locator('.dsg-portal-directory details').evaluateAll(nodes=>nodes.forEach(n=>n.open=true));
          await page.waitForTimeout(300);
          await capture('directory','.dsg-portal-directory');
        }
        if(!path) {
          await capture('header','.md-header');
          if(width===1440) {
            await page.locator('[data-dsg-docs]').click();
            await page.waitForSelector('[data-dsg-docs-drawer][open]');
            await capture('drawer','[data-dsg-docs-drawer]');
          }
        }
      }
      await page.close();
    }
  } finally {await browser.close();}
  if(process.env.DSG_AX_OUTPUT)fs.writeFileSync(process.env.DSG_AX_OUTPUT,JSON.stringify(rows,null,2)+'\n');
})().catch(err=>{console.error(err);process.exitCode=1;});
