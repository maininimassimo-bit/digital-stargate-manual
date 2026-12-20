const assert = require('node:assert/strict');
const engine = process.env.DSG_ENGINE || 'chromium';
const base = process.env.DSG_TEST_BASE_URL;

async function verify(browser, width, height) {
  const page = await browser.newPage({viewport:{width,height},serviceWorkers:'block'});
  try {
    await page.route('**/*', route => {
      const request = route.request();
      return request.method()==='GET' && request.url().startsWith(base) ? route.continue() : route.abort();
    });
    await page.goto(base);
    const keyboard = page.keyboard;
    const opener = page.locator(width < 960 ? '[data-dsg-mobile-search]' : '[data-dsg-search]');
    await opener.press('Enter');
    await page.waitForFunction(()=>document.activeElement.matches('.md-search__input'));
    await keyboard.type('emergenze');
    const first = page.locator('.md-search-result__link').first();
    await first.waitFor({state:'visible'});
    const target = new URL(await first.evaluate(el=>el.href));
    assert.equal(target.pathname,new URL('chapters/18-emergenze-recovery/',base).pathname);
    assert.equal(target.origin,new URL(base).origin);
    const visibleFocus = async () => page.waitForFunction(()=>{
      const el = document.activeElement;
      if (!el.closest('.md-search__output')) return false;
      const b = el.getBoundingClientRect();
      return [8,b.height/2].every(y=>el.contains(document.elementFromPoint(b.x+b.width/2,b.y+y)));
    },null,{timeout:4000});
    for (const key of ['ArrowDown','ArrowDown','ArrowUp']) {
      const previous = await page.evaluateHandle(()=>document.activeElement);
      await keyboard.press(key);
      await page.waitForFunction(old=>document.activeElement!==old,previous,{timeout:4000});
      await previous.dispose();
      await visibleFocus();
    }
    assert(await first.evaluate(el=>el===document.activeElement));
    await keyboard.press('Enter');
    await page.waitForURL(target.href);
    const heading = page.locator('main h1#capitolo-18-procedure-di-emergenza-e-ripristino');
    await heading.waitFor({state:'visible'});
    assert.match(await heading.innerText(),/Procedure di emergenza e ripristino/);
    assert.equal(await page.locator('#__search').isChecked(),false);
    console.log(engine,width,height,'keyboard search to chapter 18 PASS');
  } finally { await page.close(); }
}

(async()=>{
  const browser = await require('playwright')[engine].launch({channel:process.env.DSG_BROWSER_CHANNEL||undefined});
  try {
    for (const [width,height] of [[320,256],[390,340],[1440,900]]) await verify(browser,width,height);
  } finally { await browser.close(); }
})().catch(err=>{console.error(err);process.exitCode=1;});
