// Local cold search, from index request through first clickable result.
const assert=require('node:assert/strict');
const engine=process.env.DSG_ENGINE||'chromium';
const base=process.env.DSG_TEST_BASE_URL;
assert(/^http:\/\/127\.0\.0\.1:\d+\/$/.test(base));
(async()=>{
 const browser=await require('playwright')[engine].launch({channel:process.env.DSG_BROWSER_CHANNEL||undefined});
 try{
  for(const width of [390,1440,390,1440]){
   const page=await browser.newPage({viewport:{width,height:844},serviceWorkers:'block'});
   const errors=[];
   page.on('pageerror',e=>errors.push(e.message));
   await page.route('**/*',r=>r.request().method()==='GET'&&r.request().url().startsWith(base)?r.continue():r.abort());
   await page.addInitScript(()=>{
    const trace=window.searchTiming={messages:[]};
    // Material worker protocol: setup, ready, query, result. Record no payloads.
    window.Worker=class extends Worker{
     constructor(...args){
      super(...args);
      this.addEventListener('message',e=>{
       if(this!==searchWorker)return;
       if(e.data?.type===1)trace.readyAt=performance.now();
       if(e.data?.type===3)trace.messages.push(['result',performance.now()]);
      },true);
     }
     postMessage(message,...rest){
      if(message?.type===0&&Array.isArray(message.data?.docs)){
       searchWorker=this;
       trace.setup=performance.now();
      }
      if(this===searchWorker&&message?.type===2&&message.data==='emergenze')trace.messages.push(['query',performance.now()]);
      return super.postMessage(message,...rest);
     }
    };
    let searchWorker;
    document.addEventListener('input',e=>{
     if(e.target.matches('.md-search__input')&&e.target.value==='emergenze')trace.input=performance.now();
    },true);
    new MutationObserver(()=>{
     if(!trace.input||trace.dom)return;
     const link=document.querySelector('.md-search-result__link');
     if(!link)return;
     trace.dom=performance.now();
     const check=()=>{
      const a=document.querySelector('.md-search-result__link');
      const b=a?.getBoundingClientRect();
      if(a&&b.width&&b.height&&a.contains(document.elementFromPoint(b.x+b.width/2,b.y+b.height/2))){
       trace.hit=performance.now();trace.path=new URL(a.href).pathname;
      }else requestAnimationFrame(check);
     };
     requestAnimationFrame(check);
    }).observe(document,{subtree:true,childList:true});
   });
   await page.goto(base);
   await page.locator(width<960?'[data-dsg-mobile-search]':'[data-dsg-search]').click();
   await page.locator('.md-search__input').fill('emergenze');
   const ready=await page.waitForFunction(()=>window.searchTiming.hit>0,null,{timeout:20000})
    .then(()=>true,e=>{if(e.name==='TimeoutError')return false;throw e;});
   const result=await page.evaluate(()=>{
    const entries=performance.getEntriesByType('resource').filter(e=>e.name.endsWith('/search/search_index.json'));
    return {...window.searchTiming,resources:entries.map(e=>({start:e.startTime,end:e.responseEnd,bytes:e.decodedBodySize}))};
   });
   console.log(JSON.stringify({engine,version:browser.version(),width,ready,errors,...result}));
   assert(ready&&result.path==='/chapters/18-emergenze-recovery/');
   assert.equal(result.resources.length,1);
   assert(result.setup>0&&result.readyAt>=result.setup);
   const query=result.messages.find(([kind])=>kind==='query');
   assert(query&&query[1]>=result.input&&query[1]>=result.readyAt&&result.messages.some(([kind,time])=>kind==='result'&&time>=query[1]&&time<=result.dom));
   assert.deepEqual(errors,[]);
   await page.close();
  }
 }finally{await browser.close();}
})().catch(err=>{console.error(err);process.exitCode=1;});
