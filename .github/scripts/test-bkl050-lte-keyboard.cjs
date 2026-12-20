// Follow the native tab sequence without opening attachments or contacting providers.
const assert = require('node:assert/strict');
const engine = process.env.DSG_ENGINE || 'chromium';
const base = process.env.DSG_TEST_BASE_URL;

async function verify(link) {
  await link.page().waitForFunction(el => {
    if (document.activeElement !== el) return false;
    // Wrapped links can have empty space in the middle of the bounding box.
    return [...el.getClientRects()].some(r =>
      r.width && r.height && r.left >= 0 && r.right <= innerWidth &&
      el.contains(document.elementFromPoint(r.x+r.width/2, r.y+r.height/2)));
  }, await link.elementHandle(), {timeout: 3000});
}

(async () => {
  const browser = await require('playwright')[engine].launch(
    engine === 'chromium' && process.env.DSG_BROWSER_CHANNEL
      ? {channel: process.env.DSG_BROWSER_CHANNEL} : {});
  try {
    for (const [width,height] of [[320,256],[390,844],[768,844],[1440,900]]) {
      const page = await browser.newPage({viewport:{width,height}, serviceWorkers:'block'});
      await page.route('**/*', r => r.request().method()==='GET' && r.request().url().startsWith(base)
        ? r.continue() : r.abort());
      await page.goto(base+'operations/lte-manciano-2026-12-17/');
      const table = page.getByRole('table',{name:'Documentazione e allegati LTE',exact:true});
      await table.waitFor();
      const links = table.getByRole('link');
      const count = await links.count();
      assert(count >= 17);
      assert.equal(await table.locator('a[href]:not([tabindex="0"])').count(),0);
      assert.equal(await table.locator('a[href$=".pdf"]').count(),4);
      await links.first().focus();
      await page.keyboard.press('Shift+Tab');
      assert(await table.evaluate(t => !t.contains(document.activeElement)));
      for (let i=0; i<count; i++) {
        await page.keyboard.press('Tab');
        await verify(links.nth(i));
      }
      for (let i=count-2; i>=0; i--) {
        await page.keyboard.press('Shift+Tab');
        await verify(links.nth(i));
      }
      console.log(JSON.stringify({engine,version:browser.version(),width,height,count,checks:2*count-1}));
      await page.close();
    }
  } finally { await browser.close(); }
})().catch(err=>{console.error(err);process.exitCode=1;});
