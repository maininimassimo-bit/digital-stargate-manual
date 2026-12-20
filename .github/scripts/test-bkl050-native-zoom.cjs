// Browser zoom in a temporary Chromium profile. The extension requests no host permissions.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const {chromium} = require('playwright');
const base = new URL(process.env.DSG_TEST_BASE_URL || 'http://127.0.0.1:8766/');
assert(['localhost','127.0.0.1','maininimassimo-bit.github.io'].includes(base.hostname));
const extension = fs.mkdtempSync(path.join(os.tmpdir(),'bkl050-zoom-'));
const measure = () => ({
  width:innerWidth,height:innerHeight,dpr:devicePixelRatio,scale:visualViewport.scale,
  overflow:document.documentElement.scrollWidth-innerWidth,
  sizes:['main h1','main article p','.md-typeset h2','main article a:not(.headerlink)'].map(sel=>{
    const el=[...document.querySelectorAll(sel)].find(e=>e.getClientRects().length&&e.textContent.trim());
    return el? [el.textContent.trim().slice(0,20),parseFloat(getComputedStyle(el).fontSize)*devicePixelRatio] : null;
  }),
  title:document.querySelector('main h1')?.textContent.trim()
});
(async()=>{
  let context;
  try {
    fs.writeFileSync(path.join(extension,'manifest.json'), JSON.stringify({
      manifest_version:3,name:'BKL050 zoom test',version:'1.0',background:{service_worker:'zoom.js'}
    }));
    fs.writeFileSync(path.join(extension,'zoom.js'),'chrome.runtime.onInstalled.addListener(()=>{});');
    context = await chromium.launchPersistentContext('',{
      channel:'chromium',headless:true,viewport:null,
      args:['--window-size=1320,1000','--disable-extensions-except='+extension,'--load-extension='+extension]
    });
    const page = context.pages()[0];
    const worker = context.serviceWorkers()[0] || await context.waitForEvent('serviceworker',{timeout:10000});
    const zoom = level => worker.evaluate(async factor=>{
      const tabs=await chrome.tabs.query({active:true});
      if(tabs.length!==1)throw Error('Expected one isolated tab');
      await chrome.tabs.setZoom(tabs[0].id,factor);
      return chrome.tabs.getZoom(tabs[0].id);
    },level);
    await context.route('**/*',route=>{
      const url=new URL(route.request().url());
      return url.origin===base.origin && url.pathname.startsWith(base.pathname) ? route.continue() : route.abort();
    });
    const settle = () => page.evaluate(async()=>{
      await document.fonts.ready;
      await new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(done)));
    });
    console.log(JSON.stringify({version:context.browser().version()}));
    for(const route of ['roadmap/','','status/','allsky/','analytics/','analytics/dashboard/']){
      await page.goto(new URL(route,base).href);
      await settle();
      const before=await page.evaluate(measure);
      const samples=[];
      for (const factor of [2,3,4]) {
        assert(Math.abs(await zoom(factor)-factor)<1e-6);
        await page.waitForFunction(dpr=>Math.abs(devicePixelRatio-dpr)<0.01,before.dpr*factor,{timeout:5000});
        await settle();
        await page.evaluate(()=>window.scrollTo({top:0,behavior:'instant'}));
        await settle();
        const header=await page.evaluate(()=>{
          const brand=document.querySelector('.md-header__topic:first-child .md-ellipsis');
          const box=brand.getBoundingClientRect();
          const controls=[...document.querySelectorAll('.md-header__inner .md-header__button')]
            .filter(el=>el.offsetWidth && getComputedStyle(el).visibility==='visible');
          const usable=controls.every(el=>{
            const b=el.getBoundingClientRect();
            return (b.left>=box.right-1 || b.right<=box.left+1) &&
              el.contains(document.elementFromPoint(b.left+b.width/2,b.top+b.height/2));
          });
          return {width:brand.clientWidth,content:brand.scrollWidth,
            height:brand.clientHeight,contentHeight:brand.scrollHeight,controls:controls.length,usable};
        });
        const view=await page.evaluate(measure);
        const ratios=view.sizes.map((item,i)=>item && item[0]===before.sizes[i]?.[0]
          ? Number((item[1]/before.sizes[i][1]).toFixed(3)) : null);
        await page.evaluate(()=>window.scrollTo({top:document.querySelector('main h1').getBoundingClientRect().bottom+scrollY+180,behavior:'instant'}));
        const active=page.locator('.md-header__title--active');
        await active.waitFor({timeout:5000});
        await settle();
        const title=active.locator('[data-md-component="header-topic"] .md-ellipsis');
        const clipped=await title.evaluate(el=>el.scrollWidth>el.clientWidth+1);
        const trigger=active.locator('.dsg-full-title');
        assert.equal(await trigger.isVisible(),clipped);
        if(clipped){
          const expected=(await title.textContent()).trim();
          const dialog=page.getByRole('dialog',{name:'Titolo completo della pagina'});
          await trigger.focus();
          await page.keyboard.press('Enter');
          await dialog.waitFor({timeout:5000});
          assert.equal(await dialog.locator('p').textContent(),expected);
          assert(await dialog.evaluate(el=>el.scrollWidth<=el.clientWidth+1));
          await page.keyboard.press('Escape');
          await dialog.waitFor({state:'hidden',timeout:5000});
          assert(await trigger.evaluate(el=>document.activeElement===el));
          await trigger.click({timeout:5000});
          await dialog.getByRole('button',{name:'Chiudi'}).click({timeout:5000});
          assert(await trigger.evaluate(el=>document.activeElement===el));
        }
        await page.evaluate(()=>window.scrollTo({top:0,behavior:'instant'}));
        await active.waitFor({state:'detached',timeout:5000});
        await settle();
        assert.equal(await page.locator('.dsg-full-title:visible').count(),0);
        const link=page.locator('main .dsg-section-nav__heading a').first();
        await link.focus();
        await link.scrollIntoViewIfNeeded();
        const usable=await link.evaluate(el=>{
          el.scrollIntoView({block:'center',behavior:'instant'});
          const b=el.getBoundingClientRect();
          return document.activeElement===el && b.width>0 && b.left>=-1 && b.right<=innerWidth+1 &&
            el.contains(document.elementFromPoint(b.left+b.width/2,b.top+b.height/2));
        });
        samples.push({clipped,header,factor,width:view.width,height:view.height,dpr:view.dpr,scale:view.scale,
          overflow:view.overflow,ratios,usable,sameTitle:!!before.title && before.title===view.title});
      }
      for (const sample of samples) {
        const h=sample.header;
        assert(h.width>0 && h.content<=h.width+1 && h.contentHeight<=h.height+1 &&
          h.controls>=4 && h.usable,JSON.stringify(sample));
        assert(sample.sameTitle && sample.usable && sample.overflow<=1,JSON.stringify(sample));
        assert(Math.abs(sample.width*sample.factor-before.width)<=sample.factor);
        assert.equal(sample.scale,1);
        assert(sample.ratios.every(ratio=>ratio!==null && ratio>1));
        if(sample.factor>=3) assert(sample.ratios.every(ratio=>ratio>=2));
      }
      await page.keyboard.press('Enter');
      await page.waitForURL(new URL('portal-map/',base).href,{timeout:10000});
      await page.locator('main h1').first().waitFor();
      assert.equal(await zoom(1),1);
      await settle();
      const reset=await page.evaluate(measure);
      assert.equal(reset.width,before.width);
      assert.equal(reset.dpr,before.dpr);
      console.log(JSON.stringify({mapReached:true,route:route||'home',initialWidth:before.width,initialDpr:before.dpr,
        samples,restored:reset.width===before.width && reset.dpr===before.dpr}));
    }
  } finally {
    await context?.close();
    for(const file of ['manifest.json','zoom.js']) fs.rmSync(path.join(extension,file),{force:true});
    fs.rmdirSync(extension);
  }
})().catch(err=>{console.error(err);process.exitCode=1;});
