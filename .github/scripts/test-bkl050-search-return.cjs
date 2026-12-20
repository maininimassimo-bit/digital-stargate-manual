const assert = require('node:assert/strict');
const engine = process.env.DSG_ENGINE || 'chromium';
const base = process.env.DSG_TEST_BASE_URL;
(async () => {
  const browser = await require('playwright')[engine].launch({channel:process.env.DSG_BROWSER_CHANNEL||undefined});
  try {
    const page = await browser.newPage({viewport:{width:390,height:844},hasTouch:true,serviceWorkers:'block'});
    await page.route('**/*',r=>r.request().method()==='GET' && r.request().url().startsWith(base) ? r.continue() : r.abort());
    await page.goto(base);
    const button = page.locator('[data-dsg-mobile-search]');
    const input = page.locator('.md-search__input');
    const toggle = page.locator('#__search');
    await button.tap();
    await input.fill('emergenze');
    await page.locator('.md-search-result__link').first().waitFor({state:'visible',timeout:20000});
    for (const [width,height] of [[390,844],[390,340],[844,390],[844,210],[960,480],[1024,480],[390,844]]) {
      await page.setViewportSize({width,height});
      await page.waitForFunction(()=>{
        const first=document.querySelector('.md-search-result__link');
        const b=first.getBoundingClientRect();
        return first.contains(document.elementFromPoint(b.x+b.width/2,b.y+b.height/2));
      },null,{timeout:4000});
      assert(await toggle.isChecked());
      assert.equal(await input.inputValue(),'emergenze');
      assert(await input.evaluate(el=>document.activeElement===el));
    }
    for (const key of [null,'Enter','Space']) {
      if (key) await page.keyboard.press(key);
      await page.waitForFunction(()=>document.activeElement.matches('.md-search__input'),null,{timeout:3000});
      assert.equal(await button.getAttribute('aria-expanded'),'true');
      await page.keyboard.press('Escape');
      await page.waitForFunction(()=>{
        const el=document.querySelector('[data-dsg-mobile-search]');
        const b=el.getBoundingClientRect();
        return el===document.activeElement && el.contains(document.elementFromPoint(b.x+b.width/2,b.y+b.height/2));
      },null,{timeout:3000});
      assert.equal(await toggle.isChecked(),false);
      assert.equal(await button.getAttribute('aria-expanded'),'false');
    }
    await page.keyboard.press('Tab');
    assert(await page.evaluate(()=>{
      const e=document.activeElement,b=e.getBoundingClientRect();
      return !e.closest('.md-search') && e!==document.body &&
        e.contains(document.elementFromPoint(b.x+b.width/2,b.y+b.height/2));
    }));
    await page.keyboard.press('Shift+Tab');
    assert(await button.evaluate(el=>document.activeElement===el));
    for (const [width,tabIndex] of [[960,0],[1024,-1],[992,0],[390,-1]]) {
      await page.setViewportSize({width,height:480});
      await page.waitForFunction(expected=>document.querySelector('.md-search__input').tabIndex===expected,tabIndex,{timeout:3000});
      assert.equal(await button.isVisible(),width<960);
      assert.equal(await toggle.isChecked(),false);
    }
    console.log(engine,'resize, touch, Enter, Space, Escape and Tab PASS');
  } finally {await browser.close();}
})().catch(err=>{console.error(err);process.exitCode=1;});
