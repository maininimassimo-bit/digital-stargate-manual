'use strict';
const assert=require('node:assert/strict');
const http=require('node:http');
const {once}=require('node:events');
const {chromium}=require('playwright');

(async()=>{
  const path='data/home-session-summary.json';
  const server=http.createServer((req,res)=>{
    if(req.url==='/')return res.end('<!doctype html><title>Local test</title>');
    res.writeHead(200,{'Content-Type':'application/json','Content-Length':32});
    if(req.url.endsWith('partial')){
      res.write('{"private":');
      setTimeout(()=>res.destroy(),300);
    }else res.end('{}'.padEnd(32));
  });
  server.listen(0,'127.0.0.1');
  await once(server,'listening');
  let browser;
  try{
    browser=await chromium.launch({channel:process.env.DSG_BROWSER_CHANNEL||undefined});
    const page=await browser.newPage();
    const base='http://127.0.0.1:'+server.address().port+'/';
    await page.route('**/*',r=>r.request().url().startsWith(base)?r.continue():r.abort());
    await page.goto(base);
    const stop=require('./bkl050-home-requests.cjs')(page,base);
    for(const mode of ['partial','complete']){
      const event=page.waitForEvent(mode==='partial'?'requestfailed':'requestfinished',
        {predicate:req=>req.url()===base+path+'?'+mode,timeout:5000});
      const ok=await page.evaluate(async url=>{
        try{await (await fetch(url)).text();return true}catch{return false}
      },path+'?'+mode);
      await event;
      assert.equal(ok,mode==='complete');
    }
    const result=stop()[path];
    console.log(JSON.stringify(result));
    assert.deepEqual(result.transfers.map(t=>[t.status,t.phase]),
      [[200,'failed_after_headers'],[200,'finished']]);
    assert.doesNotMatch(JSON.stringify(result),/partial|complete|private|127\.0\.0\.1/);
  }finally{
    await browser?.close();
    server.close();
  }
})().catch(error=>{console.error(error);process.exitCode=1});
