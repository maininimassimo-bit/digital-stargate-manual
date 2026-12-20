// Compare pre-script home layout and typography, blocking all external requests.
const assert=require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path');
const playwright=require('playwright');
const origin='http://127.0.0.1:8766/';
const [before,after]=process.argv.slice(2).map(p=>fs.realpathSync(p));
const omitted=['analytics','roadmap','bkl-034-image-gallery','status-instruments'];
let expected=fs.readFileSync(path.join(before,'index.html'),'utf8');
for(const name of omitted){
  const tag='<link rel="stylesheet" href="styles/'+name+'.css">';
  assert(expected.includes(tag));
  expected=expected.replace(tag,'');
}
assert.equal(expected===fs.readFileSync(path.join(after,'index.html'),'utf8'),true,'Unexpected HTML changes');
async function open(browser,dir,width){
  const page=await browser.newPage({viewport:{width,height:844},reducedMotion:'reduce',serviceWorkers:'block'});
  const loaded=[];
  await page.route('**/*',r=>{
    const url=new URL(r.request().url());
    if(!url.href.startsWith(origin)||!['document','stylesheet'].includes(r.request().resourceType()))return r.abort();
    const f=fs.realpathSync(path.resolve(dir,'.'+(url.pathname==='/'?'/index.html':decodeURIComponent(url.pathname))));
    assert(f.startsWith(dir+path.sep));
    if(f.endsWith('.css'))loaded.push(url.pathname);
    return r.fulfill({path:f,contentType:f.endsWith('.css')?'text/css':'text/html; charset=utf-8'});
  });
  await page.goto(origin);
  await page.addStyleTag({content:'*,*::before,*::after {transition:none!important;animation:none!important}'});
  assert(loaded.length>4);
  for(const name of omitted)assert.equal(loaded.includes('/styles/'+name+'.css'),dir===before);
  return page;
}
async function capture(page,width,scheme){

  return page.evaluate(async scheme=>{
    document.documentElement.dataset.dsgThemeResolved=scheme==='slate'?'dark':'light';
    document.body.dataset.mdColorScheme=scheme;
    await document.fonts.ready;
    await new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(()=>done())));
    const main=document.querySelector('article.md-content__inner');
    if(!main?.querySelector('#dsg-home-title'))throw Error('Missing home');
    return [main,...main.querySelectorAll('*')].map(el=>{
      const s=getComputedStyle(el),b=el.getBoundingClientRect();
      return [el.nodeName,el.getAttribute("class"),b.x,b.y,b.width,b.height,s.display,s.visibility,s.color,s.backgroundColor,
        s.fontFamily,s.fontSize,s.fontWeight,s.lineHeight,s.overflow,s.opacity];
    });
  },scheme);
}
(async()=>{
  for(const engine of ['chromium','firefox','webkit']){
    const browser=await playwright[engine].launch(engine==='chromium'?{channel:'chrome'}:{});
    try{

      for(const width of [320,390,768,1440])for(const scheme of ['default','slate']){
        const [a,b]=await Promise.all([open(browser,before,width),open(browser,after,width)]);
        const x=await capture(a,width,scheme),y=await capture(b,width,scheme);
        assert(x.length>10);
        const mismatch=x.findIndex((v,i)=>JSON.stringify(v)!==JSON.stringify(y[i]));
        if(mismatch>=0)console.log(engine,width,scheme,x[mismatch],y[mismatch]);
        assert.deepEqual(y,x,engine+' '+width+' '+scheme);
        console.log(engine,width,scheme,x.length,'PASS');
        await Promise.all([a.close(),b.close()]);
      }
    }finally{await browser.close()}
  }
})().catch(err=>{console.error(err.message.slice(0,600));process.exitCode=1});
