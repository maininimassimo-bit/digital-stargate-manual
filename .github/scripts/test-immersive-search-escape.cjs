const assert=require('node:assert/strict');
const engine=process.env.DSG_ENGINE||'chromium';
const base=process.env.DSG_TEST_BASE_URL||'http://127.0.0.1:8766/digital-stargate-manual/';
(async()=>{
 const browser=await require('playwright')[engine].launch({headless:true,channel:process.env.DSG_BROWSER_CHANNEL||undefined});
 try{
   const page=await browser.newPage({viewport:{width:1440,height:900}});
   await page.route('**/*',route=>new URL(route.request().url()).origin===new URL(base).origin?route.continue():route.abort());
   const now=Date.now();
   await page.clock.install({time:now});
   await page.clock.pauseAt(now+1000);
   await page.goto(base+'chapters/01-introduzione/');
   const button=page.locator('[data-dsg-search]');
   const input=page.locator('.md-search__input');
   await button.focus();
   await page.keyboard.press('Enter');
   assert(await page.locator('#__search').isChecked());
   await page.keyboard.press('Escape');
   await page.clock.fastForward(250);
   const state=await page.evaluate(()=>[document.querySelector('#__search').checked,document.activeElement.matches('[data-dsg-search]')]);
   console.log(engine,state);
   assert.deepEqual(state,[false,true]);
   await page.keyboard.press('Enter');
   await input.fill('cupola');
   await page.clock.fastForward(250);
   assert.equal(await input.inputValue(),'cupola');
   await page.keyboard.press('Escape');
   await page.clock.fastForward(250);
   assert.equal(await page.locator('#__search').isChecked(),false);
 }finally{await browser.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});
