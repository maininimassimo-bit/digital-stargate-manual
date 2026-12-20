const assert = require('node:assert/strict');
const engine = process.env.DSG_ENGINE || 'chromium';
const base = process.env.DSG_TEST_BASE_URL;
(async()=>{
  const browser = await require('playwright')[engine].launch({channel:process.env.DSG_BROWSER_CHANNEL||undefined});
  try {
    for(const width of [320,1280]){
      const page = await browser.newPage({viewport:{width,height:720},serviceWorkers:'block'});
      await page.route('**/*',r=>r.request().method()==='GET' && r.request().url().startsWith(base) ? r.continue() : r.abort());
      await page.goto(base+'analytics/dashboard.html');
      const time = page.locator('header time');
      const stamp = await time.getAttribute('datetime');
      assert((await page.locator('footer').innerText()).includes(stamp));
      assert((await page.title()).includes(stamp.slice(0,10)));
      const chart = page.locator('section').filter({has:page.locator('svg')});
      const terms = await chart.locator('dt').allInnerTexts();
      const values = await chart.locator('dd').allInnerTexts();
      assert.equal(terms.length,values.length);
      assert(terms.length>0);
      const snapshot = await chart.ariaSnapshot();
      for(const [index,value] of values.entries()){
        assert(snapshot.includes(terms[index]) && snapshot.includes(value));
        assert.match(value,/Sessioni .*Integrazione .*Efficienza .*RMS medio/);
      }
      if(engine==='chromium'){
        const session=await page.context().newCDPSession(page);
        const {nodes}=await session.send('Accessibility.getFullAXTree');
        const text=nodes.filter(n=>!n.ignored && n.role.value==='StaticText').map(n=>n.name.value).join(' ');
        for(const value of values) assert(text.includes(value));
        await session.detach();
      }
      assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),width);
      const link=page.getByRole('link',{name:'Apri la dashboard Analytics corrente',exact:true});
      await page.keyboard.press('Tab');
      assert(await link.evaluate(el=>document.activeElement===el));
      await page.keyboard.press('Enter');
      await page.waitForURL(base+'analytics/dashboard/');
      await page.locator('[data-executive-dashboard]').waitFor();
      const detail=page.getByRole('link',{name:'Come sono cambiati i dati di luglio 2026',exact:true});
      await detail.waitFor();
      await detail.focus();
      await page.keyboard.press('Enter');
      await page.waitForURL(base+'project/BKL-050-DYNAMIC-DATA-ASSESSMENT-2026-12-17/#ricalcolo-analytics-di-luglio-2026');
      await page.locator('h2#ricalcolo-analytics-di-luglio-2026').waitFor();
      console.log(engine,width,stamp,terms.length,'months, text and destination PASS');
      await page.close();
    }
  } finally {await browser.close();}
})().catch(err=>{console.error(err);process.exitCode=1;});
