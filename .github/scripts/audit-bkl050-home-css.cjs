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
const cachedCSS = process.argv.includes('--cached-css');
const mode = process.argv[3];
const latency = process.argv.includes('--slow') ? 562.5 : 120;
if (!process.argv[2] || !['head','preload','navigation','inline','group','drawer','submenus'].includes(mode)) {
  throw Error('Expected a local MkDocs output directory and head, preload or navigation/inline with a second build, or group/drawer/submenus with one build, optionally --slow, --cached-css, --h2');
}
const root=fs.realpathSync(process.argv[2]);
const route=process.argv.find(arg=>arg.startsWith('--route='))?.slice(8);
if(route && (!['roadmap','analytics','status','observation-planner','mission-control'].includes(route)||mode!=='submenus'||cachedCSS))throw Error('Use submenus with roadmap, analytics, status, observation-planner or mission-control');
const source=fs.readFileSync(path.join(root,route||'','index.html'),'utf8');
let html=source,moved,css;
const grouped=mode==='group';
const members=['extra.css','portal-shell.css','theme-contrast.css'];
let groupName,groupCSS;
const drawer=mode==='drawer'||mode==='submenus';
if(route){
 const style='<style data-dsg-mobile-branches>@media screen and (max-width:76.234375em){.md-sidebar--primary .md-nav__toggle:not(:checked) ~ .md-nav{content-visibility:hidden}}</style>';
 if(!source.includes(style))throw Error('Use the generated build with the mobile branch rule');
 html=source.replace(style,'');
 moved=source;
}else if(drawer){
 if(cachedCSS || !source.includes('<style data-dsg-home-css>'))throw Error('Use an inline home build without --cached-css');
 const selector=mode==='drawer'?'[data-md-toggle="drawer"]:not(:checked) ~ .md-container .md-sidebar--primary':'.md-sidebar--primary .md-nav__toggle:not(:checked) ~ .md-nav';
 const rule='@media screen and (max-width:76.234375em){'+selector+'{content-visibility:hidden}}';
 const deployed=source.match(/\n\/\* The closed mobile branches[^*]*\*\/\s*@media[^{}]+\{[^{}]+\{[^{}]+\}\s*\}\r?\n/);
 if(deployed){
   if(deployed[0].slice(deployed[0].indexOf('@media')).replace(/\s/g,'').replace(';}','}')!==rule.replace(/\s/g,'')){
     if(mode!=='drawer')throw Error('Unexpected production rule');
   }
   html=source.replace(deployed[0],'');
 }
 moved=deployed && mode==='submenus'?source:html.replace('</head>','<style>'+rule+'</style></head>');
}else if(grouped){
 groupCSS=members.map(n=>fs.readFileSync(path.join(root,'styles',n),'utf8')).join('\n');
 groupName='styles/home-group.'+require('node:crypto').createHash('sha256').update(groupCSS).digest('hex').slice(0,16)+'.css';
 const pattern=/<link rel="stylesheet" href="styles\/extra\.css[^"]*">\s*<link rel="stylesheet" href="styles\/portal-shell\.css[^"]*">\s*<link rel="stylesheet" href="styles\/theme-contrast\.css[^"]*">/;
 const old=source.match(pattern)?.[0];
 if(!old || !source.includes('<style data-dsg-home-css>'))throw Error('Unexpected home markup');
 moved=source.replace(pattern,'<link rel="stylesheet" href="'+groupName+'">');
 css=[old];
}else{
  const hint=source.match(/<link rel="preload" as="style" href="[^"]*enterprise-home\.css[^"]*">/)?.[0];
  html=hint ? source.replace(hint,'') : source;
  css=html.match(/<link[^>]*enterprise-home\.css[^>]*>/g);
  if(css?.length!==1)throw Error('Expect one stylesheet');
  const body=html.replace('<p>'+css[0]+'</p>','');
  if(body===html || !html.includes('</head>')) throw Error('Baseline markup changed');
  const preload=css[0].replace('rel="stylesheet"','rel="preload" as="style"');
  if(hint && hint!==preload) throw Error('Stylesheet and preload URLs differ');
  moved = ['navigation','inline'].includes(mode)
    ? fs.readFileSync(path.join(fs.realpathSync(process.argv[4]),'index.html'),'utf8')
    : mode === 'head'
    ? body.replace('</head>',css[0]+'</head>')
    : hint ? source : html.replace('</head>',preload+'</head>');
  if(mode==='navigation' && (hint || moved===html || !moved.includes(css[0]))) throw Error('Expected two distinct home builds without preload');
  if (mode==='inline') {
   const sourceCSS=fs.readFileSync(path.join(root,'styles/enterprise-home.css'),'utf8').replaceAll('\r\n','\n');
   const expected=sourceCSS.replaceAll('../assets/images/osservatorio-hero.jpg','./assets/images/osservatorio-hero.jpg');
   const style='<style data-dsg-home-css>'+expected+'</style>';
   if(!moved.replaceAll('\r\n','\n').split('</head>')[0].includes(style) || moved.includes(css[0]))
     throw Error('Expected the same home CSS embedded in the second build');
  }
}
let head=false;
const types={'.html':'text/html; charset=utf-8','.css':'text/css','.js':'text/javascript','.json':'application/json','.png':'image/png','.svg':'image/svg+xml','.jpg':'image/jpeg','.webp':'image/webp'};
const server=serve((req,res)=>{
 const url=new URL(req.url,'http://127.0.0.1');
 if(cachedCSS && url.pathname==='/warm'){
   res.setHeader('content-type','text/html');
   const links=grouped && head ? '<link rel="stylesheet" href="'+groupName+'">' : css[0];
   res.end('<!doctype html><title>Warm CSS</title>'+links);
   return;
 }
 if(cachedCSS) res.setHeader('cache-control',(grouped ? url.pathname.endsWith('.css') : url.pathname==='/styles/enterprise-home.css')?'max-age=600':'no-store');
 if(grouped && url.pathname==='/'+groupName){
   res.writeHead(200,{'content-type':'text/css','content-encoding':'gzip'});
   res.end(gzipSync(groupCSS));
   return;
 }
 let f=path.resolve(root,'.'+decodeURIComponent(url.pathname==='/' || (route && url.pathname==='/'+route+'/')?url.pathname+'index.html':url.pathname));
 if(!f.startsWith(root+path.sep)||!fs.statSync(f,{throwIfNoEntry:false})?.isFile()){res.writeHead(404).end();return}
 f=fs.realpathSync(f);
 if(!f.startsWith(root+path.sep)){res.writeHead(403).end();return}
 let data=url.pathname===(route?'/'+route+'/':'/')?(head?moved:html):fs.readFileSync(f);
 res.setHeader('content-type',types[path.extname(f)]||'application/octet-stream');
 if(/\.(html|css|js|json|svg)$/.test(f)){res.setHeader('content-encoding','gzip');data=gzipSync(data)}
 res.end(data)
});
(async()=>{
 await new Promise(r=>server.listen(0,'127.0.0.1',r));
 const base=(h2?'https':'http')+'://127.0.0.1:'+server.address().port+'/';
 const browser=await chromium.launch({channel:'chrome',args:['--proxy-server=http://127.0.0.1:9','--proxy-bypass-list=127.0.0.1']});
 try{
 for(head of [false,true,true,false,true,false,false,true]){
 const page=await browser.newPage({ignoreHTTPSErrors:h2,isMobile:true,deviceScaleFactor:2,viewport:{width:390,height:844},serviceWorkers:'block'});
 // Playwright routing disables HTTP caching. The proxy blocks external providers in both modes.
 if(cachedCSS) await page.goto(base+'warm');
 else await page.route('**/*',r=>r.request().url().startsWith(base)&&r.request().method()==='GET'?r.continue():r.abort());
 const session=await page.context().newCDPSession(page);
 await session.send('Network.enable');
 await session.send('Network.emulateNetworkConditions',{offline:false,latency,downloadThroughput:latency===120?200000:184320,uploadThroughput:90000});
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
 await page.goto(base+(route?route+'/':''),{waitUntil:'commit'});
 await page.waitForFunction(()=>performance.now()>12000);
 const sample=await page.evaluate(({grouped,members,groupName})=>({
   protocol:performance.getEntriesByType('navigation')[0].nextHopProtocol,
   lcp:window.lcp,lcpNode:window.lcpNode,
   domReady:performance.getEntriesByType('navigation')[0].domContentLoadedEventEnd,
   localScripts:performance.getEntriesByType('resource').filter(e=>
     e.initiatorType==='script' && new URL(e.name).pathname.startsWith('/javascripts/')).length,
   cls:window.cls,shifts:window.shifts,
   css:performance.getEntriesByType('resource')
     .filter(e=>grouped ? [groupName,...members.map(n=>'styles/'+n)].includes(new URL(e.name).pathname.slice(1)) : e.name.includes('enterprise-home.css')).map(e=>[e.startTime,e.responseEnd,e.transferSize]),
   fcp:performance.getEntriesByName('first-contentful-paint')[0]?.startTime,
   width:document.documentElement.scrollWidth
 }),{grouped,members,groupName});
 if(h2 && sample.protocol!=='h2') throw Error("HTTP/2 required");
 if(!sample.lcp || !sample.fcp || (!drawer && sample.css.length!==(grouped ? (head?1:3) : mode==='inline' && head ? 0 : 1))) throw Error(JSON.stringify(sample));
 if(cachedCSS && sample.css.some(entry=>entry[2]!==0)) throw Error("CSS cache miss");
 if(drawer){
   sample.drawer=await page.evaluate(async ({mode,branch})=>{
     const sidebar=document.querySelector('.md-sidebar--primary');
     const submenu=sidebar.querySelector('#'+branch+' ~ .md-nav');
     const measured=mode==='drawer'?sidebar:submenu;
     const closed=getComputedStyle(measured).contentVisibility;
     const count=sidebar.querySelectorAll('a[href]').length;
     const start=performance.now();
     document.querySelector('.md-header__button[for="__drawer"]').click();
     await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));
     const framesMs=performance.now()-start;
     await new Promise(resolve=>setTimeout(resolve,700));
     const active=[...sidebar.querySelectorAll('a[href]')].filter(a=>{
       const b=a.getBoundingClientRect();
       return b.width && b.height && b.left>=0 && b.right<=innerWidth && b.top>=0 && b.bottom<=innerHeight && getComputedStyle(a).visibility==='visible';
     });
     const initial=[...sidebar.querySelectorAll('.md-nav__toggle:checked')].map(e=>e.id);
     for(const id of [...initial].reverse()){
       const back=sidebar.querySelector('#'+id+' ~ .md-nav > label[for="'+id+'"]');
       if(!back)throw Error('Missing return control '+id);
       back.click();
       await new Promise(resolve=>setTimeout(resolve,700));
     }
     if(sidebar.querySelector('#'+branch).checked)throw Error('Branch already open');
     const nestedStart=performance.now();
     sidebar.querySelector('label[for="'+branch+'"]').click();
     await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));
     const nestedMs=performance.now()-nestedStart;
     await new Promise(resolve=>setTimeout(resolve,700));
     const first=submenu.querySelector('ul > li > a');
     const rect=first.getBoundingClientRect();
     if(!document.elementFromPoint(rect.x+rect.width/2,rect.y+rect.height/2)?.closest('a')?.isSameNode(first))
       throw Error('First submenu link not reachable');
     return {branch,initial,closed,count,framesMs,nestedMs,open:getComputedStyle(measured).contentVisibility,visible:active.length};
   },{mode,branch:(route==='status'||route==='mission-control')?'__nav_3':process.argv.includes('--governance')?'__nav_6':'__nav_2'});
   const {closed,count,open,visible}=sample.drawer;
   if(!count || !visible || closed!==(head?'hidden':'visible') || open!=='visible')throw Error(JSON.stringify(sample.drawer));
 }
 console.log(JSON.stringify({mode,route,cachedCSS,latency,head,version:browser.version(),...sample}));
 await page.close();
 }
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>server.close())
