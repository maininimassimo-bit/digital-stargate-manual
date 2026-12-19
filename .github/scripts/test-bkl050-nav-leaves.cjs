// Compare the native drawer on two strict Pages builds without remote services.
const assert = require('node:assert/strict');
const path = require('node:path');
const fs = require('node:fs');
const playwright = require('playwright');
const origin = 'http://127.0.0.1:8766/';
const roots = process.argv.slice(2).map(p=>fs.realpathSync(p));
assert.equal(roots.length,2);

async function inspect(browser, root, width) {
  const page = await browser.newPage({viewport:{width,height:844},reducedMotion:'reduce'});
  try {
    await page.route('**/*',r=>{
      const url = new URL(r.request().url());
      if (!url.href.startsWith(origin) || !['document','stylesheet'].includes(r.request().resourceType())) return r.abort();
      const f=path.resolve(root,'.'+decodeURIComponent(url.pathname==='/'?'/index.html':url.pathname));
      if (!f.startsWith(root+path.sep) || !fs.statSync(f,{throwIfNoEntry:false})?.isFile()) return r.abort();
      return r.fulfill({path:f});
    });
    await page.goto(origin);
    await page.locator('.md-header__button[for="__drawer"]').click();
    await page.locator('.md-nav--primary label[for="__nav_2"]').first().click();
    await page.waitForTimeout(500);
    const drawer = page.locator('.md-sidebar--primary');
    const snapshot = await drawer.ariaSnapshot();
    assert(snapshot.includes('Mission Control'),snapshot.slice(0,200));
    const data = await drawer.evaluate(el=>{
      const iter=document.createTreeWalker(el,NodeFilter.SHOW_TEXT);
      let blank=0;
      while(iter.nextNode()) if (!iter.currentNode.data.trim()) blank++;
      const links=[...el.querySelectorAll('a[href]')].map(a=>{
        const rect=a.getBoundingClientRect();
        return [a.getAttribute('href'),a.textContent.trim(),rect.width,rect.height];
      });
      return {links,blank};
    });
    return {snapshot,...data};
  } finally {await page.close();}
}
(async()=>{
  for (const engine of ['chromium','firefox','webkit']) {
    const browser=await playwright[engine].launch({channel:engine==='chromium'?'chrome':undefined});
    try {
      for (const width of [320,390]) {
        const a=await inspect(browser,roots[0],width);
        const b=await inspect(browser,roots[1],width);
        assert.deepEqual(b.links,a.links);
        assert.equal(b.snapshot,a.snapshot);
        assert(b.blank<a.blank && b.links.length>0);
        console.log(JSON.stringify({engine,version:browser.version(),width,links:b.links.length,before:a.blank,after:b.blank}));
      }
    } finally {await browser.close();}
  }
})();
