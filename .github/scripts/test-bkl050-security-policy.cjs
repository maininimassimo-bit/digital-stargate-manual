const assert = require('node:assert/strict');
const { chromium } = require('playwright');
const fs = require('node:fs');
const http = require('node:http');
const path = require('node:path');
const root = path.resolve(process.argv[2]);
const output = process.argv[3];
const types = { '.html':'text/html; charset=utf-8','.js':'text/javascript','.mjs':'text/javascript','.css':'text/css','.json':'application/json','.png':'image/png','.jpg':'image/jpeg','.svg':'image/svg+xml','.woff2':'font/woff2' };
let objectRequests = 0;
const referers = [];
const probeHandler = (req, res) => {
  referers.push({ path: req.url, referer: req.headers.referer || null });
  res.setHeader('Access-Control-Allow-Origin', '*');
  res.setHeader('Content-Type', 'text/plain');
  res.end('probe');
};
const external = http.createServer(probeHandler);
const server = http.createServer((req, res) => {
  if (req.url === '/_bkl050-referrer') return probeHandler(req, res);
  if (req.url === '/_bkl050-object') { objectRequests++; res.end('<p>object probe</p>'); return; }
  let target = path.resolve(root, '.' + decodeURIComponent(new URL(req.url, 'http://127.0.0.1').pathname));
  if (target !== root && !target.startsWith(root + path.sep)) {res.writeHead(403);res.end();return;}
  if (fs.existsSync(target) && fs.statSync(target).isDirectory()) target = path.join(target, 'index.html');
  if (!fs.existsSync(target)) {res.writeHead(404);res.end();return;}
  res.setHeader('Content-Type', types[path.extname(target)] || 'application/octet-stream');
  fs.createReadStream(target).pipe(res);
});
(async () => {
  await Promise.all([new Promise(r => server.listen(0, '127.0.0.1', r)), new Promise(r => external.listen(0, '127.0.0.1', r))]);
  const base = `http://127.0.0.1:${server.address().port}/`;
  const cross = `http://127.0.0.1:${external.address().port}/`;
  const browser = await chromium.launch({headless:true,...(process.env.DSG_BROWSER_CHANNEL?{channel:process.env.DSG_BROWSER_CHANNEL}:{})});
  const rows=[];
  try {
    const page = await browser.newPage();
    const origins=[new URL(base).origin,new URL(cross).origin];
    await page.route('**/*', route => origins.includes(new URL(route.request().url()).origin) ? route.continue() : route.abort());
    for (const route of ['', 'status/', 'roadmap/', 'analytics/']) {
      const target=base+route+'?bkl050=probe';
      await page.goto(target,{waitUntil:'domcontentloaded'});
      const initial=await page.evaluate(()=>({policy:document.querySelector('meta[http-equiv="Content-Security-Policy"]')?.content,referrer:document.querySelector('meta[name="referrer"]')?.content,base:document.baseURI}));
      assert.equal(initial.policy,"base-uri 'none'; object-src 'none'");
      assert.equal(initial.referrer,'strict-origin-when-cross-origin');
      const before=objectRequests;
      await page.evaluate(({cross,base})=>{
        window.bkl050PolicyEvents=[];
        document.addEventListener('securitypolicyviolation',e=>window.bkl050PolicyEvents.push(e.effectiveDirective));
        const element=document.createElement('base');element.href=cross;document.head.append(element);
        const object=document.createElement('object');object.type='text/html';object.data=base+'_bkl050-object';document.body.append(object);
      },{cross,base});
      await page.waitForFunction(()=>window.bkl050PolicyEvents.includes('base-uri')&&window.bkl050PolicyEvents.includes('object-src'));
      const actual=await page.evaluate(()=>({base:document.baseURI,events:[...new Set(window.bkl050PolicyEvents)]}));
      assert.equal(actual.base,initial.base);
      assert.equal(objectRequests,before);
      await page.evaluate(async({base,cross})=>{await fetch(base+'_bkl050-referrer');await fetch(cross+'_bkl050-referrer');},{base,cross});
      const values=referers.slice(-2).map(x=>x.referer);
      assert.deepEqual(values,[target,base]);
      rows.push({route,policy:initial.policy,referrerPolicy:initial.referrer,blockedDirectives:actual.events,basePreserved:true,objectRequests:objectRequests-before,sameOriginReferrerPreserved:true,crossOriginPathOmitted:true});
    }
    await page.close();
    fs.writeFileSync(output,JSON.stringify({scope:'Isolated two-origin loopback CSP/meta referrer test. No production response header assertion or live provider calls.',rows},null,2));
    console.log(`PASS: ${rows.length} pages, base/object blocked, referrer scoped`);
  } finally {await browser.close();server.close();external.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});
