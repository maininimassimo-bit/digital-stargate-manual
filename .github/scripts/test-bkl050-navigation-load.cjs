// Hold just the late desktop stylesheet on a local Pages build.
const assert=require('node:assert/strict');
const base=process.env.DSG_TEST_BASE_URL;
assert.equal(new URL(base).hostname,'127.0.0.1');
const engine=process.env.DSG_ENGINE||'webkit';
(async()=>{
 const browser=await require('playwright')[engine].launch({channel:process.env.DSG_BROWSER_CHANNEL||undefined});
 try{
  for(const mode of ['load','failure','unrelated'])for(const width of [1157,1440,390,970]){
   const page=await browser.newPage({viewport:{width,height:900},serviceWorkers:'block'});
   const errors=[];
   page.on('pageerror',e=>errors.push(e.message));
   let release;
   const pending=new Promise(resolve=>{release=resolve});
   let reads=0;
   await page.route('**/*',async r=>{
    const url=r.request().url();
    if(!url.startsWith(base))return r.abort();
    if(new URL(url).pathname.endsWith('/styles/enterprise-navigation.css')){
     reads++;
     await pending;
     if(mode==='failure')return r.abort();
    }
    await r.continue();
   });
   const original=page.locator('[data-dsg-mobile-search]');
   const other=page.locator('[data-executive-search]');
   const nav=page.locator('.md-header .dsg-enterprise-nav');
   try{
    await page.goto(base+'analytics/dashboard/',{waitUntil:'commit'});
    await nav.waitFor({state:'attached'});
    assert.equal(await nav.evaluate(n=>getComputedStyle(n).display),'none');
    assert(await page.locator('.md-header__inner').evaluate(n=>n.offsetHeight>1&&n.offsetWidth>1));
    const initial=mode==='unrelated'?other:original;
    await initial.focus();
    assert(await initial.evaluate(el=>document.activeElement===el));
   }finally{release();}
   await page.waitForLoadState('load');
   if(mode!=='failure')await page.waitForFunction(()=>document.querySelector('link[data-dsg-enterprise-navigation]')?.sheet!=null);
   await page.evaluate(()=>document.fonts.ready.then(()=>undefined));
   await page.waitForTimeout(600);
   assert.equal(reads,1);
   const compact=await page.evaluate(()=>matchMedia('(max-width: 62rem)').matches);
   assert.equal(await nav.evaluate(n=>getComputedStyle(n).display),compact||mode==='failure'?'none':'grid');
   assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
   const expected=mode==='unrelated'?other:mode==='failure'||width===390?original:
     compact?page.locator('.md-header__inner .md-search__input'):page.locator('[data-dsg-search]');
   assert(await expected.evaluate(el=>el===document.activeElement&&el.getClientRects().length>0),engine+' '+mode+' '+width);
   if(mode==='failure'){
     await page.keyboard.press('Enter');
     await page.waitForFunction(()=>document.activeElement.matches('.md-search__input'));
     await page.keyboard.press('Escape');
     await page.waitForFunction(()=>document.activeElement.matches('[data-dsg-mobile-search]'));
   }
   assert.deepEqual(errors,[]);
   console.log(engine,width,mode,'PASS');
   await page.close();
  }
 }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
