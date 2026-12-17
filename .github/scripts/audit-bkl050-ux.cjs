const { chromium, devices } = require('playwright');
const fs = require('node:fs');
const http = require('node:http');
const path = require('node:path');
const root = path.resolve(process.argv[2]);
const output = process.argv[3];
const types = { '.html':'text/html; charset=utf-8','.js':'text/javascript','.mjs':'text/javascript','.css':'text/css','.json':'application/json','.png':'image/png','.jpg':'image/jpeg','.svg':'image/svg+xml','.woff2':'font/woff2' };
const server = http.createServer((request,response) => {
  let target = path.resolve(root,'.'+decodeURIComponent(new URL(request.url,'http://127.0.0.1').pathname));
  if(target!==root&&!target.startsWith(root+path.sep)){response.writeHead(403);response.end();return;}
  if(fs.existsSync(target)&&fs.statSync(target).isDirectory())target=path.join(target,'index.html');
  if(!fs.existsSync(target)){response.writeHead(404);response.end();return;}
  response.setHeader('Content-Type',types[path.extname(target)]||'application/octet-stream');fs.createReadStream(target).pipe(response);
});
const tasks = [
  { name:'Home to Status', start:'', link:'Stato corrente', path:'status/' },
  { name:'Home to session catalog', start:'', link:'Esplora le sessioni', path:'scientific-session-catalog/' },
  { name:'Home to Roadmap', start:'', link:'Apri roadmap', path:'roadmap/' },
  { name:'Analytics to dashboard', start:'analytics/', link:'Dashboard Analytics', path:'analytics/dashboard/' },
];
(async()=>{
 await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
 const base=`http://127.0.0.1:${server.address().port}/`;
 const browser=await chromium.launch({channel:'chrome',headless:true});const rows=[];
 try {
  for(const [profile,options] of [['desktop',{viewport:{width:1440,height:900}}],['Pixel 7 emulated',devices['Pixel 7']]])for(const colorScheme of ['light','dark']){
   const page=await browser.newPage({...options,colorScheme});
   await page.route('**/*',r=>new URL(r.request().url()).origin===new URL(base).origin?r.continue():r.abort());
   for(const task of tasks){
    const row={task:task.name,profile,colorScheme};
    try {
     await page.goto(base+task.start,{waitUntil:'domcontentloaded'});
     const link=page.getByRole('link',{name:task.link,exact:task.link!=='Stato corrente'}).first();
     await link.waitFor({state:'visible',timeout:10000});
     const start=performance.now();
     await Promise.all([page.waitForURL(base+task.path,{waitUntil:'domcontentloaded',timeout:15000}), link.click()]);
     row.elapsedMs=Math.round(performance.now()-start);
     row.destination=page.url().substring(base.length); row.passed=true;
    } catch(error){row.passed=false;row.error=String(error.message).split('\n')[0];}
    rows.push(row);
   }
   await page.close();
  }
  fs.writeFileSync(output,JSON.stringify({scope:'Synthetic Playwright click-to-DOMContentLoaded timing, not human usability or real-user CWV; loopback, external providers blocked.',version:browser.version(),rows},null,2));
  console.log(`${rows.filter(r=>r.passed).length}/${rows.length} tasks PASS`);
 } finally {await browser.close();server.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});
