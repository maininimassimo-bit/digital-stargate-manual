const {chromium}=require('playwright'),fs=require('node:fs'),path=require('node:path'),{createServer}=require('node:http'),{gzipSync}=require('node:zlib');
const h2=process.argv.includes('--h2');
function serve(handler){
 if(!h2)return createServer(handler);
 // Ephemeral loopback certificate, never written to disk.
 const pem=require('node:child_process').execFileSync(process.env.DSG_OPENSSL || 'openssl',
   ['req','-x509','-newkey','ec','-pkeyopt','ec_paramgen_curve:prime256v1','-nodes',
    '-days','1','-subj','/CN=127.0.0.1','-keyout','-','-out','-'],{encoding:'utf8',windowsHide:true});
 return require('node:http2').createSecureServer({key:pem,cert:pem},handler);
}
const root=fs.realpathSync(process.argv[2]);
let route, variant;
const types={'.html':'text/html; charset=utf-8','.css':'text/css','.js':'text/javascript','.json':'application/json','.png':'image/png','.svg':'image/svg+xml','.jpg':'image/jpeg','.webp':'image/webp'};
const server=serve((req,res)=>{
 const url=new URL(req.url,'http://127.0.0.1');
 let f=path.resolve(root,'.'+decodeURIComponent(url.pathname==='/' || (route && url.pathname==='/'+route)?url.pathname+'index.html':url.pathname));
 if(!f.startsWith(root+path.sep)||!fs.statSync(f,{throwIfNoEntry:false})?.isFile()){res.writeHead(404).end();return}
 f=fs.realpathSync(f);
 if(!f.startsWith(root+path.sep)){res.writeHead(403).end();return}
 let data=fs.readFileSync(f);
 if(url.pathname==='/'+route && variant==='base'){
   data=data.toString().replaceAll(/<link rel="preload" as="script" href="[^"]+">/g,'');
 }
 res.setHeader('content-type',types[path.extname(f)]||'application/octet-stream');
 if(/\.(html|css|js|json|svg)$/.test(f)){res.setHeader('content-encoding','gzip');data=gzipSync(data)}
 res.end(data)
});
(async()=>{
 await new Promise(r=>server.listen(0,'127.0.0.1',r));
 const base=(h2?'https':'http')+'://127.0.0.1:'+server.address().port+'/';
const browser=await chromium.launch({channel:'chrome',headless:true,args:['--proxy-server=http://127.0.0.1:9','--proxy-bypass-list=127.0.0.1','--disable-background-networking']});
try{
const results=[];

const routes = process.argv.includes('--home') ? [''] : process.argv.includes('--sections')
  ? ['allsky/', 'observation-planner/']
  : ['status/', 'analytics/', 'roadmap/'];
for(route of process.argv.includes('--map') ? ['portal-map/'] : routes)for(const [i,value] of ['base','preload','preload','base'].entries()){
variant=value;
const page=await browser.newPage({ignoreHTTPSErrors:true,isMobile:true,deviceScaleFactor:2,viewport:{width:390,height:844},serviceWorkers:'block'});
const client=await page.context().newCDPSession(page);

const errors=[];page.on('pageerror',e=>errors.push(e.message));
await client.send('Network.enable');
await client.send('Network.emulateNetworkConditions',{offline:false,latency:562.5,downloadThroughput:184320,uploadThroughput:90000});
await client.send('Emulation.setCPUThrottlingRate',{rate:4});
await page.addInitScript(()=>{
window.samples={cls:0,lcp:0};
if (location.pathname==='/') {
 const ready = new MutationObserver(()=>{
  if(document.querySelector('[data-home-snapshot-state="ready"]')){
   samples.snapshot=performance.now();
   ready.disconnect();
  }
 });
 ready.observe(document,{subtree:true,attributes:true,attributeFilter:['data-home-snapshot-state']});
}
let start=-Infinity,last=-Infinity,score=0;
new PerformanceObserver(list=>{for(const e of list.getEntries())if(!e.hadRecentInput){
if(e.startTime-last>=1000||e.startTime-start>=5000){start=e.startTime;score=0}
last=e.startTime;score+=e.value; samples.cls=Math.max(samples.cls,score)
}}).observe({type:'layout-shift',buffered:true});
new PerformanceObserver(list=>{for(const e of list.getEntries())Object.assign(samples,{lcp:e.startTime,tag:e.element?.tagName,element:e.element?.className?.toString().slice(0,90)})}).observe({type:'largest-contentful-paint',buffered:true});
});
const r=await page.goto(base+route,{timeout:90000});
if(r.status()!=200||page.url()!=base+route)throw Error(page.url());
await page.waitForTimeout(3500);
const data=await page.evaluate(()=>{
const n=performance.getEntriesByType('navigation')[0];
return {...samples,dcl:n.domContentLoadedEventEnd,load:n.loadEventEnd,ttfb:n.responseStart,htmlBytes:n.encodedBodySize,htmlEnd:n.responseEnd,protocol:n.nextHopProtocol,fcp:performance.getEntriesByName('first-contentful-paint')[0]?.startTime,blocking:performance.getEntriesByType('resource').filter(e=>e.renderBlockingStatus==='blocking').map(e=>[new URL(e.name).pathname.split('/').pop(),Math.round(e.responseEnd),e.encodedBodySize])}});
if(!route && !data.snapshot)throw Error('Missing ready snapshot');
if(!data.lcp||!data.fcp)throw Error('missing paint');

const hints=await page.locator('link[rel=preload][as=script]').count();
if(errors.length||data.protocol!=='h2'||hints!==(variant==='base'?0:route==='status/'?16:route?39:9))throw Error(JSON.stringify({errors,hints,data}));
console.log(JSON.stringify({route,variant,i,chrome:browser.version(),...data}));
await page.context().close();
}
}finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1}).finally(()=>server.close());
