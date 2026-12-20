const assert = require('node:assert/strict');
const engine = process.env.DSG_ENGINE || 'chromium';
const base = process.env.DSG_TEST_BASE_URL;
(async()=>{
  const browser = await require('playwright')[engine].launch({channel:process.env.DSG_BROWSER_CHANNEL||undefined});
  try {
    for (const javaScriptEnabled of [false,true]) {
      const page = await browser.newPage({viewport:{width:320,height:640},javaScriptEnabled,serviceWorkers:'block'});
      await page.route('**/*',r=>r.request().method()==='GET' && r.request().url().startsWith(base) ? r.continue() : r.abort());
      for (const day of [14,15,16]) {
        const id = '2026-07-'+day+'_2026-07-'+(day+1);
        await page.goto(base+'session-reports/2026/07/'+id+'/report-sessione/');
        const note = page.locator('article [data-session-raw-review]');
        assert.equal(await note.count(),1);
        assert.equal(await note.getAttribute('role'),'note');
        assert(await note.isVisible());
        assert(await note.evaluate(el=>el.scrollWidth<=el.clientWidth+1));
        const link = note.getByRole('link',{name:'Consulta la verifica dei file RAW',exact:true});
        await link.focus();
        await page.keyboard.press('Enter');
        await page.waitForURL(base+'project/BKL-050-DYNAMIC-DATA-ASSESSMENT-2026-12-17/#q3-raw-01-sessioni-di-luglio');
        for (let n=0;n<50 && (await page.evaluate(()=>document.fonts.status))==='loading';n++) await page.waitForTimeout(100);
        assert.equal(await page.evaluate(()=>document.fonts.status),'loaded');
        assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
        const visible = () => page.evaluate(()=>{
          const h=document.querySelector(':target');
          if (!h || h.tagName!=='H2' || !h.textContent.includes('Q3-RAW-01')) return false;
          const b=h.getBoundingClientRect();
          return h.contains(document.elementFromPoint(b.left+8,b.top+10));
        });
        // Browser timers may be disabled along with page scripts.
        for (let attempt=0;attempt<50 && !(await visible());attempt++) await page.waitForTimeout(100);
        assert(await visible(),engine+' '+day+' JS='+javaScriptEnabled);
      }
      console.log(engine,javaScriptEnabled,'three direct reports PASS');
      await page.close();
    }
  } finally {await browser.close();}
})().catch(err=>{console.error(err);process.exitCode=1;});
