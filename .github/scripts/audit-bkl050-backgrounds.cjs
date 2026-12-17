const {chromium} = require('playwright');
const fs = require('node:fs');
const path = require('node:path');
const dir = process.env.DSG_AX_DIR;
const base = process.env.DSG_TEST_BASE_URL;
if (!dir || !['localhost', '127.0.0.1'].includes(new URL(base).hostname)) throw Error('Use an isolated local build and DSG_AX_DIR');
fs.mkdirSync(dir, {recursive:true});

(async () => {
  const browser = await chromium.launch({channel:process.env.DSG_BROWSER_CHANNEL || undefined});
  try {
    for (const width of [390,1440]) for (const theme of ['light','dark']) {
      const page = await browser.newPage({viewport:{width,height:900},colorScheme:theme,reducedMotion:'reduce'});
      await page.route('**/*', r=>new URL(r.request().url()).origin === new URL(base).origin ? r.continue() : r.abort());
      for (const route of ['', 'status/', 'roadmap/', 'analytics/']) {
        await page.goto(base+route,{waitUntil:'domcontentloaded'});
        await page.waitForTimeout(1000);
        await page.addScriptTag({path:require.resolve('axe-core/axe.min.js')});
        const data = await page.evaluate(async () => {
          const result = await axe.run({runOnly:{type:'rule',values:['color-contrast','link-in-text-block','aria-prohibited-attr']}});
          const nodes = result.incomplete.filter(x=>x.id==='color-contrast').flatMap(x=>x.nodes);
          const items = nodes.map(({target})=>{
            const sel=target[0];
            const el=document.querySelector(sel);
            if (!el || document.querySelectorAll(sel).length!==1) return {sel,skip:'selector'};
            const css=getComputedStyle(el);
            const rects=[];
            for(const child of el.childNodes) {
              if(child.nodeType!==3 || !child.textContent.trim()) continue;
              const range=document.createRange();
              range.selectNodeContents(child);
              for(const r of range.getClientRects()) if(r.width>2 && r.height>2) rects.push([r.x,r.y,r.width,r.height]);
            }
            if(!rects.length) return {sel,skip:'no-direct-text'};
            for(let parent=el;parent;parent=parent.parentElement) {
              const c=getComputedStyle(parent);
              if(c.opacity!=='1'||c.filter!=='none'||c.mixBlendMode!=='normal'||c.backgroundClip==='text') return {sel,skip:'effects'};
            }
            const color=css.webkitTextFillColor;
            if(!color.startsWith('rgb(')) return {sel,skip:'alpha-or-non-rgb'};
            const size=parseFloat(css.fontSize),bold=Number(css.fontWeight)>=700;
            return {sel,rects,color:color.match(/\d+/g).map(Number),threshold:size>=24||(bold&&size>=18.667)?3:4.5};
          });
          return {items,scheme:document.body.dataset.mdColorScheme,axe:result.testEngine.version,
            pending:result.incomplete.map(x=>[x.id,x.nodes.length]),violations:result.violations.map(x=>x.id),
            links:[...document.querySelectorAll('[data-dsg-page="status/index.md"] > p > a, .dsg-roadmap-source > a')].map(a=>[a.textContent.trim(),getComputedStyle(a).textDecorationLine])};
        });
        const prefix=path.join(dir,[route.replace('/','')||'home',width,theme].join('-'));
        await page.screenshot({path:prefix+'.png',fullPage:true,animations:'disabled',
          style:'* { -webkit-text-fill-color:transparent !important; text-shadow:none !important; }'});
        fs.writeFileSync(prefix+'.json', JSON.stringify(data));
        console.log(prefix,data.items.length,data.links.length);
      }
      await page.close();
    }
  } finally {await browser.close();}
})().catch(err=>{console.error(err);process.exitCode=1;});
