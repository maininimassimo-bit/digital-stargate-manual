// Compare the extracted review bundle with the same Pages snapshot used to build it.
const assert=require('node:assert/strict');
const path=require('node:path');
const fs=require('node:fs');
const {pathToFileURL}=require('node:url');
const docs=require('../../docs/project/evidence/BKL-050-R5-READERS-2026-12-30.json').results;
const base='https://maininimassimo-bit.github.io/digital-stargate-manual/';
const [dir,site]=process.argv.slice(2);
const manifest=require('../../docs/project/evidence/BKL-050-R6-CELLS-2026-12-30.json').results;
assert.equal(manifest.length,33);
const mixed=process.argv.includes('--r9');
const pins={
 'audit-v11.pdf':'d71d6fa207f50bda0084186f078802ff1f206f55e4af4f7c30bb8dfb277efac6',
 'profili.pdf':'ede9050043c915eefafe870e973903270e3b3a2156fe7eff7d7eb9aed50b2058'
};
const isR9=file=>mixed&&Object.hasOwn(pins,file);
for(const {file,sha256} of manifest){
 const bytes=fs.readFileSync(path.join(dir,file));
 assert.equal(require('node:crypto').createHash('sha256').update(bytes).digest('hex'),isR9(file)?pins[file]:sha256,file);
}
async function scan(page,engine){
 if(engine!=='chromium'||!process.argv.includes('--axe'))return;
 await page.addScriptTag({path:require.resolve('axe-core')});
 const violations=await page.evaluate(async()=>{
  const results=await window.axe.run({runOnly:{type:'tag',
    values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}});
  return results.violations.map(v=>[v.id,v.nodes.length]);
 });
 assert.deepEqual(violations,[],page.url());
}
const url=name=>pathToFileURL(path.resolve(dir,name)).href;
(async()=>{
 for(const engine of ['chromium','firefox','webkit']){
  const browser=await require('playwright')[engine].launch(engine==='chromium'?{channel:'chrome'}:{});
  try {
   const page=await browser.newPage({offline:engine!=='webkit',viewport:{width:320,height:680}});
   // WebKit's offline emulation also rejects file: navigation on Windows.
   await page.route(/^https?:/,route=>route.abort());
   const remote=[];
   page.on('request',r=>{if(/^https?:/.test(r.url()))remote.push(r.url())});
   await page.goto(url('index.html'));
   await scan(page,engine);
   const links=await page.locator('a').evaluateAll(nodes=>nodes.map(a=>a.href));
   assert.equal(new Set(links).size,33);
   assert(await page.evaluate(()=>document.documentElement.scrollWidth<=320));
   for(const link of links){
    await page.keyboard.press('Tab');
    assert.equal(await page.evaluate(()=>document.activeElement.href),link);
   }
   let total=0, wide=0, cells=0;
   for(const {file,html} of docs){
    const target=url(file.replace(/\.pdf$/,'.html'));
    assert(links.includes(target));
    await page.goto(target);
    assert.equal(await page.locator('nav a').first().evaluate(a=>a.href),url('index.html'));
    assert.equal(await page.locator('nav a').nth(1).evaluate(a=>a.href),url(file));
    assert.equal(await page.locator('nav a').nth(1).innerText(),isR9(file)?'PDF r9 locale':'PDF r6 locale',file);
    const source=fs.readFileSync(path.join(site,html.route,'index.html'),'utf8');
    const result=await page.evaluate(({source,address})=>{
     const src=new DOMParser().parseFromString(source,'text/html').querySelector('article');
     src.querySelectorAll('nav,.headerlink').forEach(n=>n.remove());
     const article=document.querySelector('article');
     const collect=root=>[root.textContent.replace(/\s+/g,' '),
      [...root.querySelectorAll('a')].map(a=>new URL(a.getAttribute('href'),address).href),
      [...root.querySelectorAll('th,td')].map(c=>[c.tagName,c.textContent,c.scope,c.id,c.getAttribute('headers')])];
     if(JSON.stringify(collect(src))!==JSON.stringify(collect(article)))throw Error(address);
     article.querySelectorAll('details').forEach(d=>d.open=true);
     const regions=[...article.querySelectorAll('[role=region]')].filter(r=>r.querySelector('table'));
     for(const r of regions){
      if(r.tabIndex!==0||!r.getAttribute('aria-label')||getComputedStyle(r).overflowX!=='auto')throw Error('region '+address);
     }
     return {width:document.documentElement.scrollWidth,regions:regions.length,
      wide:regions.filter(r=>r.scrollWidth>r.clientWidth).length,cells:article.querySelectorAll('td').length};
    },{source,address:base+html.route});
    await scan(page,engine);
    assert.equal(result.width,320,file);
    assert.equal(result.regions,html.roles.table,file);
    total+=result.regions;wide+=result.wide;cells+=result.cells;
    if(file==='profili.pdf'){
     const first=page.locator('[role=region]:has(table)').first();
     await first.focus();
     await page.keyboard.press('ArrowRight');
     await page.waitForFunction(()=>document.activeElement.scrollLeft>0,null,{timeout:3000});
    }
   }
   assert.deepEqual(remote,[]);
   assert.equal(total,73);
   assert.equal(cells,12130);
   console.log(engine,browser.version(),{total,wide,cells});
  }finally{await browser.close()}
 }
})().catch(err=>{console.error(err);process.exitCode=1});
