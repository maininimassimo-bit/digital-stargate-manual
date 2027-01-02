import { createGzip } from 'node:zlib';
import { createServer } from 'node:http';
import { createReadStream, existsSync, statSync, writeFileSync, mkdirSync } from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
const modules = process.env.DSG_LIGHTHOUSE_NODE_MODULES;
if (!modules) throw new Error('Set DSG_LIGHTHOUSE_NODE_MODULES to the isolated node_modules directory');
const { default: lighthouse } = await import(pathToFileURL(path.resolve(modules, 'lighthouse/core/index.js')));
const { launch } = await import(pathToFileURL(path.resolve(modules, 'chrome-launcher/dist/index.js')));
const { default: desktopConfig } = await import(pathToFileURL(path.resolve(modules, 'lighthouse/core/config/desktop-config.js')));
const root = path.resolve(process.argv[2]);
const output = path.resolve(process.argv[3]);
mkdirSync(output, { recursive: true });
const mime = { '.html':'text/html; charset=utf-8','.js':'text/javascript','.mjs':'text/javascript','.css':'text/css','.json':'application/json','.svg':'image/svg+xml','.png':'image/png','.jpg':'image/jpeg','.woff2':'font/woff2' };
const server = createServer((req,res)=>{
  let target=path.resolve(root,'.'+decodeURIComponent(new URL(req.url,'http://127.0.0.1').pathname));
  if(target!==root&&!target.startsWith(root+path.sep)){res.writeHead(403);res.end();return;}
  if(existsSync(target)&&statSync(target).isDirectory())target=path.join(target,'index.html');
  if(!existsSync(target)){res.writeHead(404);res.end();return;}
  res.setHeader('Content-Type',mime[path.extname(target)]||'application/octet-stream');
  const stream=createReadStream(target);
  if (process.argv[6]==='--gzip' && /\bgzip\b/.test(req.headers['accept-encoding'] || '') && /\.(html|js|mjs|css|json|svg)$/.test(target)) {
    res.setHeader('Content-Encoding','gzip');
    stream.pipe(createGzip()).pipe(res);
  } else stream.pipe(res);
});
await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
const base=`http://127.0.0.1:${server.address().port}/`;
const missionOnly = process.argv[4] === '--mission-mobile';
const plannerOnly = process.argv[4] === '--planner-mobile';
const homeOnly = process.argv[4] === '--home-mobile';
const priority = process.argv[4] === '--priority';
const method = process.argv[5] ?? 'simulate';
if ((process.argv[6] && process.argv[6]!=='--gzip') || (process.argv[4] && !homeOnly && !plannerOnly && !missionOnly && !priority) || !['simulate','devtools'].includes(method)) {
  throw new Error('Expected [--home-mobile|--planner-mobile|--mission-mobile|--priority [simulate|devtools [--gzip]]]');
}
const summary=[];
let chrome;
try {
 chrome=await launch({chromeFlags:['--headless=new','--disable-background-networking','--proxy-server=http://127.0.0.1:9','--proxy-bypass-list=127.0.0.1']});
 const routes = ['', 'status/', 'roadmap/', 'analytics/'];
 if (priority) routes.push('mission-control/', 'observation-planner/');
 for (const route of missionOnly ? ['mission-control/'] : plannerOnly ? ['observation-planner/'] : homeOnly ? [''] : routes) for (const preset of (homeOnly || plannerOnly || missionOnly) ? ['mobile'] : ['mobile','desktop']) {
  const flags={...(method==='devtools'?{maxWaitForLoad:120000}:{}),throttlingMethod:method,port:chrome.port,output:'json',logLevel:'error',onlyCategories:['performance'],blockedUrlPatterns:['https://*']};
  const result=await lighthouse(base+route,flags,preset==='desktop'?desktopConfig:undefined);
  const lhr=result.lhr;
  const {formFactor,screenEmulation,throttling,throttlingMethod}=lhr.configSettings;
  const mobile=preset==='mobile';
  const profile={formFactor,screenEmulation,throttling,throttlingMethod};
  if(lhr.runtimeError || formFactor!==preset || screenEmulation.disabled ||
     screenEmulation.mobile!==mobile || screenEmulation.width!==(mobile?412:1350) ||
     screenEmulation.height!==(mobile?823:940) || throttlingMethod!==method ||
     throttling.cpuSlowdownMultiplier!==(mobile?4:1)) {
    throw new Error(JSON.stringify({route,preset,profile,error:lhr.runtimeError}));
  }
  const name=`${route.replaceAll('/','')||'home'}-${preset}`;
  writeFileSync(path.join(output,`${name}.json`),result.report);
  const metrics=Object.fromEntries(['largest-contentful-paint','cumulative-layout-shift','total-blocking-time','first-contentful-paint','speed-index','server-response-time'].map(k=>[k,lhr.audits[k]?.numericValue??null]));
  const row={route,preset,profile,gzip:process.argv[6]==='--gzip',warnings:lhr.runWarnings,version:lhr.lighthouseVersion,score:lhr.categories.performance.score,runtimeError:lhr.runtimeError??null,metrics};summary.push(row);console.log(JSON.stringify(row));
  writeFileSync(path.join(output,'summary.json'),JSON.stringify({scope:'Isolated loopback, external providers blocked; lab metrics, not field INP',summary},null,2));
 }
}finally{if(chrome)await chrome.kill();server.close();}
