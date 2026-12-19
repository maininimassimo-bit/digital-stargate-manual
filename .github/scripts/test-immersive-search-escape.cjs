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
   const shortcuts=await browser.newPage({viewport:{width:320,height:780}});
   await shortcuts.route('**/*',route=>new URL(route.request().url()).origin===new URL(base).origin?route.continue():route.abort());
   const chapter=base+'chapters/01-introduzione/';
   await shortcuts.goto(chapter);
   const control=shortcuts.getByRole('checkbox',{name:'Scorciatoie a carattere singolo'});
   await control.waitFor();
   assert(await control.isChecked());
   await control.press('Space');
   assert(!await control.isChecked());
   assert(await control.evaluate(el=>el.getBoundingClientRect().width>=24 && document.documentElement.scrollWidth<=innerWidth));
   await shortcuts.reload();
   await control.waitFor();
   assert(!await control.isChecked());
   const verifyOff=async()=>{
     await shortcuts.evaluate(()=>document.activeElement.blur());
     for(const key of ['f','s','/','p',',','n','.']){
       await shortcuts.keyboard.press(key);
       assert.equal(await shortcuts.locator('#__search').isChecked(),false,key);
       assert.equal(shortcuts.url(),chapter,key);
     }
   };
   await verifyOff();
   await shortcuts.setViewportSize({width:1440,height:900});
   await shortcuts.locator('[data-dsg-search]').first().click();
   await shortcuts.keyboard.type('fs/p,n.');
   assert.equal(await shortcuts.locator('.md-search__input').inputValue(),'fs/p,n.');
   await shortcuts.keyboard.press('Escape');
   await verifyOff();
   await shortcuts.reload();
   await control.press('Space');
   assert(await control.isChecked());
   await shortcuts.evaluate(()=>document.activeElement.blur());
   await shortcuts.keyboard.press('/');
   await shortcuts.waitForFunction(()=>document.querySelector('#__search').checked,null,{timeout:3000});
   await shortcuts.keyboard.press('Escape');
   await shortcuts.addInitScript(()=>{const set=Storage.prototype.setItem;Storage.prototype.setItem=function(key,value){
     if(key==='dsg.characterShortcuts.v1')throw new Error('Storage disabled');
     return set.call(this,key,value);
   };});
   await shortcuts.reload();
   await control.press('Space');
   assert.match(await shortcuts.locator('.dsg-shortcuts [role=status]').textContent(),/solo per questa pagina/);
   await verifyOff();
   await shortcuts.close();
   console.log(engine,'PASS: character shortcuts, preference, storage failure, search input');
 }finally{await browser.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});
