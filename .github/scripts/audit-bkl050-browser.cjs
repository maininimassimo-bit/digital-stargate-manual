const { chromium } = require('playwright');
const fs = require('fs');
const http = require('http');
const path = require('path');
const root = path.resolve(process.argv[2]);
const output = process.argv[3];
const routes = ['', 'status/', 'roadmap/', 'analytics/'];
const mime = { '.html':'text/html; charset=utf-8', '.js':'text/javascript', '.css':'text/css', '.json':'application/json', '.svg':'image/svg+xml', '.png':'image/png', '.jpg':'image/jpeg', '.woff2':'font/woff2' };
const server = http.createServer((req,res)=>{
  const url = new URL(req.url,'http://127.0.0.1');
  let target=path.resolve(root,'.'+decodeURIComponent(url.pathname));
  if (!target.startsWith(root+path.sep) && target!==root) {res.writeHead(403);res.end();return;}
  if(fs.existsSync(target)&&fs.statSync(target).isDirectory())target=path.join(target,'index.html');
  if(!fs.existsSync(target)){res.writeHead(404);res.end();return;}
  res.setHeader('Content-Type',mime[path.extname(target)]||'application/octet-stream');fs.createReadStream(target).pipe(res);
});
(async()=>{
 await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
 const base=`http://127.0.0.1:${server.address().port}/`;
 const rows=[]; let browser;
 try {
  for(const channel of ['chrome','msedge']) {
   browser=await chromium.launch({channel,headless:true});
   for(const width of [390,768,1440]) for(const colorScheme of ['light','dark']) {
    const page=await browser.newPage({viewport:{width,height:900},colorScheme});
    await page.route('**/*',r=>new URL(r.request().url()).origin===new URL(base).origin?r.continue():r.abort());
    await page.addInitScript(()=>{globalThis.auditVitals={lcp:null,cls:0};try{new PerformanceObserver(list=>{for(const e of list.getEntries())globalThis.auditVitals.lcp=e.startTime;}).observe({type:'largest-contentful-paint',buffered:true});new PerformanceObserver(list=>{for(const e of list.getEntries())if(!e.hadRecentInput)globalThis.auditVitals.cls+=e.value;}).observe({type:'layout-shift',buffered:true});}catch{}});
    for(const route of routes){
     const errors=[];const capture=e=>errors.push(e.message);page.on('pageerror',capture);
     const response=await page.goto(base+route,{waitUntil:'domcontentloaded'});await page.waitForTimeout(1200);
     const result=await page.evaluate(()=>{const n=performance.getEntriesByType('navigation')[0];return {overflow:document.documentElement.scrollWidth>innerWidth+1,scrollWidth:document.documentElement.scrollWidth,innerWidth,lang:document.documentElement.lang,h1:document.querySelectorAll('.md-content h1').length,scheme:document.body.dataset.mdColorScheme,ttfb:n?.responseStart??null,lcp:globalThis.auditVitals.lcp,cls:globalThis.auditVitals.cls,unnamedButtons:[...document.querySelectorAll('button')].filter(e=>e.getClientRects().length&&!e.innerText.trim()&&!e.getAttribute('aria-label')&&!e.getAttribute('aria-labelledby')&&!e.getAttribute('title')).length};});
     rows.push({route,channel,browserVersion:browser.version(),width,colorScheme,status:response?.status(),...result,errors});page.off('pageerror',capture);
    }
    await page.close();
   }
   await browser.close();browser=null;
  }
  fs.writeFileSync(output,JSON.stringify({scope:'Isolated local browser sample; external network blocked; 1.2s observation window; not Lighthouse, not INP or real-user CWV, not WCAG conformance',rows},null,2));
  console.log(`Measured ${rows.length} browser cases; overflow=${rows.filter(r=>r.overflow).length}; errors=${rows.filter(r=>r.errors.length).length}`);
 } finally {if(browser)await browser.close();server.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});
