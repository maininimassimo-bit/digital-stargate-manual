const fs=require('node:fs');
const path=require('node:path');
const engine=process.env.DSG_ENGINE||'chromium';
const base=process.env.DSG_TEST_BASE_URL;
const root=process.argv[2];
if(new URL(base).hostname!=='127.0.0.1')throw Error('Local build only');
const files=fs.readdirSync(root,{recursive:true}).filter(x=>x.endsWith('.html')).map(x=>x.split(path.sep).join('/')).sort();
(async()=>{
 const browser=await require('playwright')[engine].launch({channel:process.env.DSG_BROWSER_CHANNEL||undefined});
 try{
  const context=await browser.newContext({viewport:{width:320,height:640},javaScriptEnabled:false,serviceWorkers:'block'});
  await context.route('**/*',r=>r.request().method()==='GET'&&r.request().url().startsWith(base)?r.continue():r.abort());
  let cursor=0, failed=0;
  if (!files.length) throw Error("No HTML documents found");
  async function worker(){
   const page=await context.newPage();
   while(cursor<files.length){
    const file=files[cursor++];
    try{
     const response=await page.goto(base+file.split('/').map(encodeURIComponent).join('/'));
     if(response.status()!==200)throw Error('HTTP '+response.status());
     for(let i=0;i<50 && (await page.evaluate(()=>document.fonts.status))==='loading';i++) await page.waitForTimeout(100);
     const result=await page.evaluate(()=>{
      const width=document.documentElement.scrollWidth;
      const beyond=width>320?[...document.querySelectorAll('body *')].filter(e=>{
       const b=e.getBoundingClientRect();
       return b.right>320 && e.parentElement.getBoundingClientRect().right<=320 &&
         !e.closest('[data-static-scroll],pre,.md-sidebar,.md-search');
      }).slice(0,8).map(e=>[e.tagName,e.className?.baseVal||String(e.className),Math.round(e.getBoundingClientRect().right)]):[];
      return {width,fonts:document.fonts.status,beyond};
     });
     if(result.width>320 || result.fonts!=='loaded') failed++;
     console.log(JSON.stringify({file,...result}));
    }catch(error){failed++;console.log(JSON.stringify({file,error:error.name}));}
   }
   await page.close();
  }
  await Promise.all(Array.from({length:2},worker));
  if(failed) process.exitCode=1;
 }finally{await browser.close();}
})().catch(err=>{console.error(err);process.exitCode=1;});
