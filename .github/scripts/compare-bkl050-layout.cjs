// Compare the external-script-free viewport for two isolated Pages builds served on loopback.
const assert = require('node:assert/strict');
const pw = require('playwright');
const {createHash} = require('node:crypto');
const bases = process.argv.slice(2);
assert.equal(bases.length,2);
for (const base of bases) assert.equal(new URL(base).hostname,'127.0.0.1');
const routes = ['', 'status/', 'roadmap/', 'analytics/', 'mission-control/', 'observation-planner/'];
(async()=>{
  for (const engine of ['chromium','firefox','webkit']) {
    const browser = await pw[engine].launch(engine==='chromium' ? {channel:'chrome'} : {});
    try {
      for (const route of routes) {
        const pages = [];
        for (const base of bases) {
          const page = await browser.newPage({reducedMotion:'reduce'});
          pages.push(page);
          await page.route('**/*', r=>r.request().resourceType()!=='script' && r.request().url().startsWith(base) ? r.continue() : r.abort());
          assert.equal((await page.goto(base+route)).status(),200);
          assert.equal(await page.locator('body[data-dsg-immersive-layout]').count(),pages.length-1);
          await page.addStyleTag({content:'*,*::before,*::after{transition:none!important;animation:none!important}'});
        }
        for (const width of [390,1440]) for (const theme of ['default','slate']) {
          const digests = [], frames=[];
          for (const page of pages) {
            await page.setViewportSize({width,height:900});
            await page.evaluate(async theme=>{
              document.body.dataset.mdColorScheme=theme;
              void document.body.offsetWidth;
              await Promise.all([...document.images].filter(img=>img.getBoundingClientRect().top<innerHeight && img.getBoundingClientRect().bottom>0).map(img=>img.decode().catch(()=>{})));
              await document.fonts.ready;
              await new Promise(resolve=>setTimeout(resolve,300));
              await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));
            },theme);
            const png = await page.screenshot({animations:'disabled',timeout:10000});
            await page.waitForTimeout(200);
            const repeat = await page.screenshot({animations:'disabled',timeout:10000});
            if (!png.equals(repeat)) {
              console.error('Unstable viewport',engine,route,width,theme,pages.indexOf(page));
              process.exitCode=1;
            }
            frames.push(png);digests.push(createHash('sha256').update(png).digest('hex'));
          }
          console.log(JSON.stringify({engine,route,width,theme,digests}));
          if (digests[0]!==digests[1]) {process.exitCode=1; if(process.env.DSG_DIFF_DIR) frames.forEach((f,i)=>require('node:fs').writeFileSync(require('node:path').join(process.env.DSG_DIFF_DIR, [engine,route.replace('/',''),width,theme,i].join('-')+'.png'),f));}
        }
        for (const page of pages) await page.close();
      }
    } finally { await browser.close(); }
  }
})().catch(err=>{console.error(err);process.exitCode=1;});
