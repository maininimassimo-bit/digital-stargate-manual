// Run against a local Pages build, separately for baseline and candidate.
const assert = require('node:assert/strict');
const {webkit,devices} = require('playwright');
const base = process.env.DSG_TEST_BASE_URL;
assert.equal(new URL(base).hostname,'127.0.0.1');
(async()=>{
  const browser = await webkit.launch();
  try {
    for (const scheme of ['light','dark']) {
      for (let trial=1;trial<=6;trial++) {
        const page=await browser.newPage({...devices['iPhone 13'],colorScheme:scheme});
        const errors=[], widths=[];
        let reads=0;
        page.on('pageerror',error=>errors.push(error.message));
        await page.route('**/*',route=>{
          const url=route.request().url();
          if (!url.startsWith(base)) return route.abort();
          if (new URL(url).pathname.endsWith('/styles/enterprise-navigation.css')) reads++;
          return route.continue();
        });
        const response=await page.goto(base);
        assert.equal(response.status(),200);
        await page.waitForSelector('.dsg-enterprise-nav',{state:'attached'});
        await page.waitForTimeout(600);
        const initialErrors=errors.length;
        const check=async()=>{
          const layout=await page.evaluate(()=>({
            width:innerWidth,scroll:document.documentElement.scrollWidth,
            menu:getComputedStyle(document.querySelector('.dsg-enterprise-nav')).display,
            compact:matchMedia('(max-width: 62rem)').matches,
            styles:document.querySelectorAll('link[data-dsg-enterprise-navigation]').length
          }));
          assert.equal(layout.styles,1);
          assert.equal(layout.menu==='none',layout.compact);
          assert(layout.scroll<=layout.width+1);
          widths.push(layout.width);
        };
        await check();
        for (const width of [1440,320,1440,390]) {
          await page.setViewportSize({width,height:844});
          await page.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>requestAnimationFrame(r)))));
          await check();
        }
        await page.locator('.md-header__button[for="__search"]').click();
        await page.locator('.md-search__input').fill('PixInsight');
        const result=page.locator('.md-search-result__link').first();
        const bulkSearch=await result.waitFor({state:'visible',timeout:5000}).then(()=>true,error=>{
          if (error.name!=='TimeoutError') throw error;
          return false;
        });
        if (!bulkSearch) {
          await page.locator('.md-search__input').press('End');
          await result.waitFor({state:'visible'});
        }
        await page.keyboard.press('Escape');
        await page.waitForTimeout(300);
        assert.equal(reads,1);
        console.log(JSON.stringify({version:browser.version(),scheme,trial,widths,reads,bulkSearch,initialErrors,errors}));
        await page.close();
      }
    }
  } finally {await browser.close();}
})().catch(err=>{console.error(err);process.exitCode=1;});
