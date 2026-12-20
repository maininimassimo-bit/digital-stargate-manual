const {chromium}=require('playwright'),fs=require('node:fs'),path=require('node:path'),{createServer}=require('node:http'),{gzipSync}=require('node:zlib');
const mode = process.argv[3];
if (!process.argv[2] || !['head','preload','navigation'].includes(mode)) {
  throw Error('Expected a local MkDocs output directory and head, preload or navigation with a second build');
}
const root=fs.realpathSync(process.argv[2]);
const source=fs.readFileSync(path.join(root,'index.html'),'utf8');
const hint=source.match(/<link rel="preload" as="style" href="[^"]*enterprise-home\.css[^"]*">/)?.[0];
const html=hint ? source.replace(hint,'') : source;
const css=html.match(/<link[^>]*enterprise-home\.css[^>]*>/g);
if(css?.length!==1)throw Error('Expect one stylesheet');
const body=html.replace('<p>'+css[0]+'</p>','');
if(body===html || !html.includes('</head>')) throw Error('Baseline markup changed');
const preload=css[0].replace('rel="stylesheet"','rel="preload" as="style"');
if(hint && hint!==preload) throw Error('Stylesheet and preload URLs differ');
const moved = mode === 'navigation'
  ? fs.readFileSync(path.join(fs.realpathSync(process.argv[4]),'index.html'),'utf8')
  : mode === 'head'
  ? body.replace('</head>',css[0]+'</head>')
  : hint ? source : html.replace('</head>',preload+'</head>');
if(mode==='navigation' && (hint || moved===html || !moved.includes(css[0]))) throw Error('Expected two distinct home builds without preload');
let head=false;
const types={'.html':'text/html; charset=utf-8','.css':'text/css','.js':'text/javascript','.json':'application/json','.png':'image/png','.svg':'image/svg+xml','.jpg':'image/jpeg','.webp':'image/webp'};
const server=createServer((req,res)=>{
 const url=new URL(req.url,'http://127.0.0.1');
 let f=path.resolve(root,'.'+decodeURIComponent(url.pathname==='/'?'/index.html':url.pathname));
 if(!f.startsWith(root+path.sep)||!fs.statSync(f,{throwIfNoEntry:false})?.isFile()){res.writeHead(404).end();return}
 f=fs.realpathSync(f);
 if(!f.startsWith(root+path.sep)){res.writeHead(403).end();return}
 let data=url.pathname==='/'?(head?moved:html):fs.readFileSync(f);
 res.setHeader('content-type',types[path.extname(f)]||'application/octet-stream');
 if(/\.(html|css|js|json|svg)$/.test(f)){res.setHeader('content-encoding','gzip');data=gzipSync(data)}
 res.end(data)
});
(async()=>{
 await new Promise(r=>server.listen(0,'127.0.0.1',r));
 const base='http://127.0.0.1:'+server.address().port+'/';
 const browser=await chromium.launch({channel:'chrome'});
 try{
 for(head of [false,true,true,false,true,false,false,true]){
 const page=await browser.newPage({isMobile:true,deviceScaleFactor:2,viewport:{width:390,height:844},serviceWorkers:'block'});
 await page.route('**/*',r=>r.request().url().startsWith(base)&&r.request().method()==='GET'?r.continue():r.abort());
 const session=await page.context().newCDPSession(page);
 await session.send('Network.enable');
 await session.send('Network.emulateNetworkConditions',{offline:false,latency:120,downloadThroughput:200000,uploadThroughput:90000});
 await session.send('Emulation.setCPUThrottlingRate',{rate:4});
 await page.addInitScript(()=>{
   window.cls=0;
   window.shifts=[];
   let first=0,last=0,total=0;
   new PerformanceObserver(list=> {
     for(const e of list.getEntries()){
       if(e.hadRecentInput) continue;
       if(!total || e.startTime-last>=1000 || e.startTime-first>=5000){
         first=e.startTime;
         total=0;
       }
       last=e.startTime;
       total+=e.value;
       window.cls=Math.max(window.cls,total);
       window.shifts.push({time:e.startTime,value:e.value,sources:e.sources.map(s=>({
         node:s.node?.nodeName,classes:s.node?.className?.toString(),
         from:s.previousRect.toJSON(),to:s.currentRect.toJSON()
       }))});
     }
   }).observe({type:'layout-shift',buffered:true});
   new PerformanceObserver(list=>{
     for(const e of list.getEntries()){
       window.lcp=[e.startTime,e.element?.className];
       window.lcpNode=[e.element?.tagName,e.element?.id,e.element?.parentElement?.className];
     }
   }).observe({type:'largest-contentful-paint',buffered:true});
 });
 await page.goto(base,{waitUntil:'commit'});
 await page.waitForFunction(()=>performance.now()>12000);
 const sample=await page.evaluate(()=>({
   lcp:window.lcp,lcpNode:window.lcpNode,
   domReady:performance.getEntriesByType('navigation')[0].domContentLoadedEventEnd,
   localScripts:performance.getEntriesByType('resource').filter(e=>
     e.initiatorType==='script' && new URL(e.name).pathname.startsWith('/javascripts/')).length,
   cls:window.cls,shifts:window.shifts,
   css:performance.getEntriesByType('resource')
     .filter(e=>e.name.includes('enterprise-home.css')).map(e=>[e.startTime,e.responseEnd]),
   fcp:performance.getEntriesByName('first-contentful-paint')[0]?.startTime,
   width:document.documentElement.scrollWidth
 }));
 if(!sample.lcp || !sample.fcp || sample.css.length!==1) throw Error(JSON.stringify(sample));
 console.log(JSON.stringify({mode,head,version:browser.version(),...sample}));
 await page.close();
 }
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>server.close())
