// Hold or fail only the Material index. Never contact external providers.
const assert = require('node:assert/strict');
const engine = process.env.DSG_ENGINE || 'chromium';
const base = process.env.DSG_TEST_BASE_URL;
(async () => {
  const browser = await require('playwright')[engine].launch(engine==='chromium' && process.env.DSG_BROWSER_CHANNEL
    ? {channel:process.env.DSG_BROWSER_CHANNEL} : {});
  try {
    for (const [width,height] of [[320,256],[390,800],[844,390],[959,800],[960,800],[992,800]]) {
      const page = await browser.newPage({viewport:{width,height},serviceWorkers:'block'});
      await page.route('**/*',r=>r.request().method()==='GET' && r.request().url().startsWith(base)
        ? r.continue() : r.abort());
      await page.goto(base);
      await page.locator(width<960?'[data-dsg-mobile-search]':'.md-search__input').click();
      await page.locator('.md-search__input').fill('emergenze');
      const first = page.locator('.md-search-result__link').first();
      await first.waitFor({state:'visible',timeout:20000});
      await page.waitForFunction(()=>{
        const a=document.querySelector('.md-search-result__link');
        const b=a?.getBoundingClientRect();
        return a && a.contains(document.elementFromPoint(b.x+b.width/2,b.y+b.height/2));
      },null,{timeout:4000});
      const panel = await page.locator('.md-search__scrollwrap').evaluate(el=>el.clientHeight);
      if (width<960) assert(panel>height/2);
      await first.click({timeout:5000});
      assert.equal(page.url().split(/[?#]/)[0],base+'chapters/18-emergenze-recovery/');
      console.log(JSON.stringify({engine,width,height,panel,mode:'open'}));
      await page.close();
    }
    for (const [width,mode] of [[390,'slow'],[1440,'slow'],[320,'failure'],[1440,'failure'],[390,'close']]) {
      const page = await browser.newPage({viewport:{width,height:800},serviceWorkers:'block'});
      let release;
      const gate = new Promise(resolve=>{ release=resolve; });
      const errors = [];
      page.on('pageerror', e=>errors.push(e.message));
      await page.route('**/*',async r=>{
        const url = r.request().url();
        if (r.request().method()!=='GET' || !url.startsWith(base)) return r.abort();
        if (url===base+'search/search_index.json') {
          if (mode==='failure') return r.fulfill({status:503,body:'Unavailable'});
          await gate;
        }
        return r.continue();
      });
      await page.goto(base,{waitUntil:'domcontentloaded'});
      const button = page.locator(width<600?'[data-dsg-mobile-search]':'[data-dsg-search]');
      await button.click();
      const input = page.locator('.md-search__input');
      const notice = page.locator('[data-dsg-search-wait]');
      const map = notice.locator(':scope > a');
      const titles = notice.locator('[data-dsg-menu-matches] a');
      await input.fill('emergenze');
      assert.equal(await notice.count(),0);
      if (mode==='close') {
        await page.keyboard.press('Escape');
        await page.waitForTimeout(5400);
        assert.equal(await notice.count(),0);
        release();
      } else {
        await map.waitFor({state:'visible',timeout:8500});
        const emergency = base+'chapters/18-emergenze-recovery/';
        assert.equal(await titles.first().evaluate(a=>a.href),emergency);
        await input.fill('xyz_no_match_9999');
        assert.equal(await titles.count(),0);
        await input.fill('recovery EMERGENZE');
        assert.equal(await titles.first().evaluate(a=>a.href),emergency);
        await input.fill('emergenze');
        assert.equal(await map.evaluate(a=>a.href),base+'portal-map/');
        assert.equal(await input.inputValue(),'emergenze');
        assert(await input.evaluate(e=>document.activeElement===e));
        await page.waitForTimeout(300);
        assert(await map.evaluate(a=>[...a.getClientRects()].some(b=>
          a.contains(document.elementFromPoint(b.x+b.width/2,b.y+b.height/2)))));
        if (mode==='failure' || width===1440) {
          await page.keyboard.press('Tab');
          assert(await map.evaluate(a=>a===document.activeElement));
        }
        if (width===1440) {
          await page.keyboard.press('Tab');
          assert(await titles.first().evaluate(a=>a===document.activeElement));
        }
        if (mode==='failure') {
          await page.keyboard.press('Enter');
          await page.waitForURL(width===1440?emergency:base+'portal-map/',{waitUntil:'domcontentloaded',timeout:8000});
        } else {
          release();
          await page.locator('.md-search-result__link').first().waitFor({state:'visible',timeout:20000});
          assert.equal(await input.inputValue(),'emergenze');
          if (width===1440) {
            assert(await titles.first().evaluate(a=>a===document.activeElement));
            await page.keyboard.press('Shift+Tab');
            assert(await map.evaluate(a=>a===document.activeElement));
            await page.keyboard.press('Shift+Tab');
            assert(await input.evaluate(e=>document.activeElement===e));
          }
          await notice.waitFor({state:'detached',timeout:3000});
          await page.waitForFunction(()=>{
            const a=document.querySelector('.md-search-result__link');
            const b=a?.getBoundingClientRect();
            return a && a.contains(document.elementFromPoint(b.x+b.width/2,b.y+b.height/2));
          },null,{timeout:4000});
        }
      }
      if (mode!=='failure') assert.deepEqual(errors,[]);
      else assert(errors.every(message=>message.includes('Service Unavailable')));
      console.log(JSON.stringify({engine,width,mode,errors}));
      await page.close();
    }
  } finally {await browser.close();}
})().catch(err=>{console.error(err);process.exitCode=1;});
