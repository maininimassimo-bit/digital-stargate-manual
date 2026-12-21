// Offline comparison only. The generated worker and the search index remain untouched.
const assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const base=process.env.DSG_TEST_BASE_URL;
assert(/^http:\/\/127\.0\.0\.1:\d+\/$/.test(base));
const engine=process.env.DSG_ENGINE||'chromium';
const hash=data=>createHash('sha256').update(data).digest('hex');
const queries=['emergenze','roadmap','BKL-050','accessibilit\u00e0','M 27','PHD2 RMS','fotografia',
 'qualit\u00e0','"Digital StarGate"','target','LTE','Wi-Fi','SICUREZZA','calibrazione','zzznotfound'];
(async()=>{
 const browser=await require('playwright')[engine].launch({channel:process.env.DSG_BROWSER_CHANNEL||undefined});
 try{
  const page=await browser.newPage({serviceWorkers:'block'});
  const current=process.env.DSG_MATERIAL_VERSION!=='9.7.7';
  const src='assets/javascripts/workers/'+(current?'search.a7633da7.min.js':'search.2c215733.min.js');
  const get=async path=>{
   const response=await page.request.get(base+path,{maxRedirects:0});
   assert.equal(response.status(),200);
   return response.body();
  };
  const worker=await get(src),index=await get('search/search_index.json');
  assert.equal(hash(worker),current?'da1b3df5e5f00cc73083c9e21ff0ec28bde85cd247057bdd05b7a167e5903bd4':'cfb35333fafd6d2eb148eba21452849fb7fbde32fdfbf986836573f963106188');
  const original=worker.toString();
  const html=(await get('index.html')).toString();
  const config=JSON.parse(html.match(/<script id="__config" type="application\/json">([^<]+)<\/script>/)[1]);
  assert(/^assets\/javascripts\/workers\/dsg-search\.[a-f0-9]{16}\.js$/.test(config.search));
  const candidate=(await get(config.search)).toString();
  assert(config.search.endsWith(hash(candidate).slice(0,16)+'.js'));
  assert.notEqual(candidate,original);
  const prove=process.env.DSG_PROVE_INDEX==='1';
  const inspect=source=>source.replace('function Fe(t)',`async function fingerprint(){
 const digest=async value=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(JSON.stringify(value)))),n=>n.toString(16).padStart(2,'0')).join('');
 const index=de.index.toJSON();
 const out={};
 for(const [key,items] of Object.entries({...index,table:[...de.table],map:[...de.map]})){
  const chunks=[];
  if(Array.isArray(items)){
   for(let i=0;i<items.length;i+=256)chunks.push(await digest(items.slice(i,i+256)));
  }else chunks.push(await digest(items));
  out[key]={count:items.length,sha256:await digest(chunks)};
 }
 return out;
}`+'function Fe(t)').replace('de=new U(t.data),{type:1}', 'de=new U(t.data),{type:1,proof:yield fingerprint()}');
  let mode;
  await page.route('**/*',r=>{
   const url=r.request().url();
   if(!url.startsWith(base)||r.request().method()!=='GET')return r.abort();
   if(url===base)return r.fulfill({contentType:'text/html',body:'<title>Worker trial</title>'});
   if(url===base+src)return r.fulfill({contentType:'text/javascript',body:prove?inspect(mode==='base'?original:candidate):mode==='base'?original:candidate});
   if(url===base+'search/search_index.json')return r.fulfill({contentType:'application/json',body:index});
   return r.continue();
  });
  await page.goto(base);
  let expected;
  let proof;
  for(mode of prove?['base','candidate']:['base','candidate','candidate','base','base','candidate']){
   const run=await page.evaluate(async({src,queries})=>{
    const data=await (await fetch('search/search_index.json')).json();
    data.options={suggest:true};
    const worker=new Worker(src);
    const send=(type,data)=>new Promise((resolve,reject)=>{
     const timer=setTimeout(()=>reject(Error('Worker timeout')),60000);
     worker.onerror=e=>{clearTimeout(timer);reject(Error(e.message))};
     worker.onmessage=e=>{clearTimeout(timer);resolve(e.data)};
     worker.postMessage({type,data});
    });
    try{
     const t=performance.now();
     const ready=await send(0,data);
     const ms=performance.now()-t;
     if(ready.type!==1)throw Error('Missing ready');
     const answers=[];
     for(const q of queries){
      const response=await send(2,q);
      if(response.type!==3||!Array.isArray(response.data.items))throw Error('Bad result');
      const digest=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(JSON.stringify(response.data)));
      answers.push([q,response.data.items.length,Array.from(new Uint8Array(digest),n=>n.toString(16).padStart(2,'0')).join('')]);
     }
     return {ms,entries:data.docs.length,proof:ready.proof,answers};
    }finally{worker.terminate()}
   },{src,queries});
   assert(run.answers[0][1]>0&&run.answers.at(-1)[1]===0);
   if(prove){
    assert(run.proof?.invertedIndex.count>0&&run.proof?.map.count>0);
    proof??=run.proof;
    assert.deepEqual(run.proof,proof);
   }
   expected??=run.answers;
   assert.deepEqual(run.answers,expected);
   console.log(JSON.stringify({engine,version:browser.version(),mode,ms:run.ms,entries:run.entries,
    worker:hash(mode==='base'?original:candidate),index:hash(index),proof:run.proof,answers:run.answers}));
  }
 }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
