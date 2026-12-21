// Hold just the late desktop stylesheet on a local Pages build.
const assert=require('node:assert/strict');
const base=process.env.DSG_TEST_BASE_URL;
assert.equal(new URL(base).hostname,'127.0.0.1');
const engine=process.env.DSG_ENGINE||'webkit';
(async()=>{
 const browser=await require('playwright')[engine].launch({channel:process.env.DSG_BROWSER_CHANNEL||undefined});
 try{
  for(const width of [1157,1440,390]){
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
    }
    await r.continue();
   });
   const nav=page.locator('.md-header .dsg-enterprise-nav');
   try{
    await page.goto(base+'analytics/dashboard/',{waitUntil:'commit'});
    await nav.waitFor({state:'attached'});
    assert.equal(await nav.evaluate(n=>getComputedStyle(n).display),'none');
    assert(await page.locator('.md-header__inner').evaluate(n=>n.offsetHeight>1&&n.offsetWidth>1));
   }finally{release();}
   await page.waitForLoadState('load');
   await page.waitForFunction(()=>document.querySelector('link[data-dsg-enterprise-navigation]')?.sheet!=null);
   await page.evaluate(()=>document.fonts.ready.then(()=>undefined));
   await page.waitForTimeout(600);
   assert.equal(reads,1);
   const compact=await page.evaluate(()=>matchMedia('(max-width: 62rem)').matches);
   assert.equal(await nav.evaluate(n=>getComputedStyle(n).display),compact?'none':'grid');
   assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
   assert.deepEqual(errors,[]);
   console.log(engine,width,compact?'compact':'desktop','PASS');
   await page.close();
  }
 }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
