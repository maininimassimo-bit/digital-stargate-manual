// Revisit exclusions from audit-bkl050-backgrounds.cjs using the browser compositor.
const fs = require('node:fs');
const path = require('node:path');
const {chromium} = require('playwright');
const {DSG_TEST_BASE_URL:base, DSG_AX_DIR:input, DSG_AX_SPOT:output} = process.env;
if (!input || !output || !['localhost','127.0.0.1'].includes(new URL(base).hostname))
  throw Error('Local server and separate input/output folders required');
fs.mkdirSync(output, {recursive:true});

(async () => {
  const browser = await chromium.launch({channel:process.env.DSG_BROWSER_CHANNEL || undefined});
  try {
    for (const file of fs.readdirSync(input).filter(f => f.endsWith('.json'))) {
      const id = path.basename(file,'.json');
      if (process.env.DSG_AX_CASE && id !== process.env.DSG_AX_CASE) continue;
      const [route,width,colorScheme] = id.split('-');
      if (!/^(analytics|home|roadmap|status)-(390|1440)-(light|dark)$/.test(id)) throw Error(id);
      const source = JSON.parse(fs.readFileSync(path.join(input,file)));
      const page = await browser.newPage({viewport:{width:+width,height:900},colorScheme,reducedMotion:'reduce'});
      await page.route('**/*',r => new URL(r.request().url()).origin === new URL(base).origin ? r.continue() : r.abort());
      // Only in the isolated test tab, keep periodic refresh from replacing
      // measured text nodes between the three screenshot captures.
      if (route === 'status') await page.clock.install();
      await page.goto(base + (route === 'home' ? '' : route+'/'));
      await page.waitForTimeout(1000);
      if (route === 'status') await page.clock.pauseAt(new Date(await page.evaluate(() => Date.now()) + 500));
      if (await page.evaluate(() => document.body.dataset.mdColorScheme) !== source.scheme) throw Error(id);
      await page.addStyleTag({content:'* {scroll-behavior:auto!important;animation:none!important;transition:none!important}'});
      const rows = [];
      for (const [i,item] of source.items.entries()) {
        const reason = item.skip || (item.rects.every(([x,y,w,h]) => y+.7*h<0 || x+.85*w<0 || x+.15*w>=+width) ? 'outside' : null);
        if (!reason) continue;
        const el = page.locator(item.sel);
        const row = {i,reason,sel:item.sel};
        rows.push(row);
        if (await el.count() !== 1) {row.skip='selector';continue;}
        if (reason === 'no-direct-text') {
          row.skip=await el.evaluate(e => [...e.childNodes].some(n => n.nodeType===3 && n.textContent.trim()) ? 'changed' : 'no-direct-text');
          continue;
        }
        await el.evaluate(e => e.scrollIntoView({block:'center',behavior:'instant'}));
        await page.waitForTimeout(100);
        Object.assign(row,await el.evaluate(e => {
          const css=getComputedStyle(e), size=parseFloat(css.fontSize);
          const fill=css.webkitTextFillColor;
          const threshold=size>=24 || (Number(css.fontWeight)>=700 && size>=18.667) ? 3 : 4.5;
          const ranges=[], points=[];
          for (const n of e.childNodes) {
            if (n.nodeType!==3 || !n.textContent.trim()) continue;
            const r=document.createRange(); r.selectNodeContents(n); ranges.push(r);
            for (const b of r.getClientRects()) {
              for (const dx of [.15,.32,.5,.68,.85]) for (const dy of [.3,.5,.7]) {
                const x=Math.floor(b.x+dx*b.width),y=Math.floor(b.y+dy*b.height);
                if (e.contains(document.elementFromPoint(x,y))) points.push([x,y]);
              }
            }
          }
          if (!points.length) return {skip:'no-visible-points'};
          CSS.highlights.set('probe',new Highlight(...ranges));
          const xs=points.map(p=>p[0]),ys=points.map(p=>p[1]);
          const x=Math.min(...xs),y=Math.min(...ys);
          return {fill,threshold,points:points.map(([a,b])=>[a-x,b-y]),
            clip:{x,y,width:Math.max(...xs)-x+1,height:Math.max(...ys)-y+1}};
        }));
        if (row.skip) continue;
        // Highlight the same ranges with transparent, actual and control fills.
        for (const [kind,color] of [['bg','transparent'],['fg',row.fill],['control','#ff00ff']]) {
          const style=await page.addStyleTag({content:'* { -webkit-text-fill-color:transparent!important;text-shadow:none!important } ::highlight(probe){background-color:'+color+';color:transparent}'});
          await page.screenshot({clip:row.clip,path:path.join(output,id+'-'+i+'-'+kind+'.png')});
          await style.evaluate(e=>e.remove());
        }
        await page.evaluate(()=>CSS.highlights.delete('probe'));
      }
      fs.writeFileSync(path.join(output,file),JSON.stringify(rows));
      console.log(id,rows.length);
      await page.close();
    }
  } finally {await browser.close();}
})().catch(err=>{console.error(err);process.exitCode=1;});
