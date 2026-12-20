// Synthetic text-only scaling, independent of browser zoom and device scaling.
const assert = require('node:assert/strict');
const engine = process.env.DSG_ENGINE || 'chromium';
const base = new URL(process.env.DSG_TEST_BASE_URL || 'http://127.0.0.1:8766/');
(async () => {
  const browser = await require('playwright')[engine].launch({headless:true,
    ...(process.env.DSG_BROWSER_CHANNEL ? {channel:process.env.DSG_BROWSER_CHANNEL} : {})});
  try {
    for (const width of [1280,390,320]) {
      const page = await browser.newPage({viewport:{width,height:900},serviceWorkers:'block'});
      await page.route('**/*',r=>new URL(r.request().url()).origin===base.origin?r.continue():r.abort());
      await page.goto(new URL('roadmap/',base).href);
      await page.evaluate(()=>document.fonts.ready.then(()=>undefined));
      const mobile = width < 1000;
      if (mobile) {
        await page.locator('.md-header__button[for="__drawer"]').click();
        await page.waitForFunction(()=>Math.abs(document.querySelector('.md-sidebar--primary').getBoundingClientRect().left)<1);
      }
      const result = await page.locator('.md-sidebar--primary').evaluate(async root=>{
        const labels = [...root.querySelectorAll('.md-ellipsis,.md-nav__title')].filter(el=>
          el.getBoundingClientRect().width && el.textContent.trim() && getComputedStyle(el).visibility==='visible');
        const sizes = labels.map(el=>parseFloat(getComputedStyle(el).fontSize));
        const clipped = () => labels.filter(el=>el.clientWidth && (el.scrollWidth>el.clientWidth+2 || el.scrollHeight>el.clientHeight+2))
          .map(el=>el.textContent.trim().slice(0,55));
        const before = clipped();
        labels.forEach((el,i)=>el.style.setProperty('font-size',sizes[i]*2+'px','important'));
        await document.fonts.ready;
        await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));
        return {count:labels.length,before,after:clipped(),
          doubled:labels.every((el,i)=>Math.abs(parseFloat(getComputedStyle(el).fontSize)-2*sizes[i])<0.01),
          target:labels.some(el=>el.textContent.trim()==='Governance e documentazione'),
          overflow:document.documentElement.scrollWidth-innerWidth};
      });

      assert(result.target && result.doubled && result.count>5 && result.overflow<=1);
      assert.deepEqual(result.before,[]);
      assert.deepEqual(result.after,[]);
      if (mobile) {
        const drawer = page.locator('#__drawer');
        for (let depth=0;depth<6 && await drawer.isChecked();depth++) {
          const label = await page.waitForFunction(()=>{
            const title = document.elementFromPoint(16,24)?.closest('label.md-nav__title');
            return title && Math.abs(title.getBoundingClientRect().left)<1 ? title : null;
          },null,{timeout:5000});
          await label.asElement().click({timeout:5000});
          await page.waitForFunction(el=>!document.querySelector('#__drawer').checked ||
            !el.contains(document.elementFromPoint(16,24)),label,{timeout:5000});
        }
        assert.equal(await page.locator('#__drawer').isChecked(),false);
      }
      console.log(engine,width,JSON.stringify(result));
      await page.close();
    }
  } finally { await browser.close(); }
})().catch(err=>{console.error(err);process.exitCode=1;});
