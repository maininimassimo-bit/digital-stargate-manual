// Local Chrome only. A restores the original catalog URL in memory. B serves the build unchanged.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const http = require('node:http');
const path = require('node:path');
const {gzipSync} = require('node:zlib');
const {chromium} = require('playwright');
const root = fs.realpathSync(process.argv[2]);
const mime = {html:'text/html; charset=utf-8',js:'text/javascript',mjs:'text/javascript',css:'text/css',json:'application/json',svg:'image/svg+xml',jpg:'image/jpeg',png:'image/png',woff2:'font/woff2'};
const network = {offline:false,latency:100,downloadThroughput:500000,uploadThroughput:200000};
const compact = 'data/home-session-summary.json';
const full = 'data/scientific-session-catalog.json';
const order = 'ABBA' + 'BAAB';
let variant;
const cache = new Map();
const server = http.createServer((req,res)=>{
  const relative = decodeURIComponent(new URL(req.url,'http://localhost').pathname).slice(1) || 'index.html';
  const file = path.resolve(root,relative);
  if (!file.startsWith(root+path.sep) || !fs.existsSync(file) || !fs.statSync(file).isFile() ||
      !fs.realpathSync(file).startsWith(root+path.sep)) return res.writeHead(404).end();
  const key = relative==='javascripts/homepage-effects.js' ? variant+relative : relative;
  if (!cache.has(key)) {
    const ext = path.extname(file).slice(1);
    let bytes = fs.readFileSync(file);
    if (key==='Ajavascripts/homepage-effects.js') bytes = Buffer.from(bytes.toString().replace(compact,full));
    const headers = {'Content-Type':mime[ext]||'application/octet-stream','Cache-Control':'no-store'};
    if (['html','js','mjs','css','json','svg'].includes(ext)) {
      bytes = gzipSync(bytes);
      headers['Content-Encoding']='gzip';
    }
    cache.set(key,{bytes,headers});
  }
  const {headers,bytes} = cache.get(key);
  res.writeHead(200,headers).end(bytes);
});

(async()=>{
  const browser = await chromium.launch({channel:'chrome',args:['--disable-background-networking','--proxy-server=http://127.0.0.1:9','--proxy-bypass-list=127.0.0.1']});
  const samples = [];
  let reference;
  try {
    await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
    const base = 'http://127.0.0.1:'+server.address().port+'/';
    for (variant of order) {
      const page = await browser.newPage({viewport:{width:412,height:823},locale:'it-IT',serviceWorkers:'block'});
      const errors = [];
      page.on('pageerror',err=>errors.push(err.message));
      const client = await page.context().newCDPSession(page);
      await client.send('Network.enable');
      await client.send('Network.setBlockedURLs',{urls:['https://*']});
      await client.send('Network.emulateNetworkConditions',network);
      await page.addInitScript(()=>{
        performance.setResourceTimingBufferSize(500);
        window.snapshots = [];
        new MutationObserver(records=>{
          for (const {target} of records) {
            if (target.dataset.homeSnapshotLoading!=='false') continue;
            const ready = performance.now();
            const fields = ['current-package','current-detail','latest-session','latest-detail','session-count','session-totals','session-records','freshness','latest-freshness','refresh-status'];
            window.snapshots.push({ready,state:target.dataset.homeSnapshotState,
              values:fields.map(key=>target.querySelector('[data-home-'+key+']').textContent)});
          }
        }).observe(document,{subtree:true,attributes:true,attributeFilter:['data-home-snapshot-loading']});
      });
      await page.goto(base,{waitUntil:'domcontentloaded',timeout:90000});
      await page.waitForFunction(()=>window.snapshots.length>0);
      await page.locator('[data-home-pause]').first().click();
      await page.waitForLoadState('networkidle',{timeout:90000});
      const start = await page.evaluate(()=>{
        const start = performance.now();
        document.querySelector('[data-home-refresh]').click();
        return start;
      });
      await page.waitForFunction(()=>window.snapshots.length===2);
      const {snapshots,resources} = await page.evaluate(paths=>({
        snapshots:window.snapshots,
        resources:performance.getEntriesByType('resource').filter(r=>paths.includes(r.name)).map(r=>({
          url:new URL(r.name).pathname,begin:r.startTime,end:r.responseEnd,bytes:r.encodedBodySize
        }))
      }),[base+compact,base+full]);
      assert.deepEqual(errors,[]);
      assert.equal(resources.length,2);
      for (const r of resources) {
        assert.equal(r.url,'/'+(variant==='A'?full:compact));
        assert(r.bytes>0 && r.end>r.begin);
      }
      for (const s of snapshots) {
        assert.equal(s.state,'ready');
        reference ??= s.values;
        assert.deepEqual(s.values,reference);
      }
      const sample = {variant,initialMs:snapshots[0].ready,fromRequestMs:snapshots[0].ready-resources[0].begin,
        manualMs:snapshots[1].ready-start,resources};
      samples.push(sample);
      console.error(variant,Math.round(sample.initialMs),Math.round(sample.manualMs));
      await page.close();
    }
    const medians = {};
    for (const label of 'AB') {
      medians[label]={};
      for (const metric of ['initialMs','fromRequestMs','manualMs']) {
        const values=samples.filter(s=>s.variant===label).map(s=>s[metric]).sort((a,b)=>a-b);
        medians[label][metric]=(values[1]+values[2])/2;
      }
    }
    console.log(JSON.stringify({version:browser.version(),network,order,medians,samples,identicalFields:reference.length},null,2));
  } finally {await browser.close();server.close();}
})().catch(err=>{console.error(err);process.exitCode=1;});
