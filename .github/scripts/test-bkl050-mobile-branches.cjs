const assert=require('node:assert/strict');
const pw=require('playwright');
const base=process.env.DSG_TEST_BASE_URL;
(async()=>{
 const engines=process.env.DSG_ENGINE?[process.env.DSG_ENGINE]:['chromium','firefox','webkit'];
 for(const engine of engines){
  const browser=await pw[engine].launch(engine==='chromium' && process.env.DSG_BROWSER_CHANNEL?{channel:process.env.DSG_BROWSER_CHANNEL}:{});
  try{
   for(const [width,height] of [[320,256],[844,390],[390,844]])for(const route of ['roadmap','analytics','status']){
    const page=await browser.newPage({viewport:{width,height},serviceWorkers:'block'});
    await page.route('**/*',r=>r.request().url().startsWith(base)&&r.request().method()==='GET'?r.continue():r.abort());
    await page.goto(base+route+'/');
    const opener=page.getByRole('button',{name:'Menu di navigazione',exact:true});
    const sidebar=page.locator('.md-sidebar--primary');
    const initial=await sidebar.locator('input.md-nav__toggle:checked').evaluateAll(nodes=>nodes.map(e=>e.id));
    assert.deepEqual(initial,[{roadmap:'__nav_6',analytics:'__nav_3',status:'__nav_2'}[route]]);
    async function focused(locator){
     await page.waitForTimeout(480);
     assert(await locator.evaluate(el=>{
       const b=el.getBoundingClientRect();
       return document.activeElement===el && el.contains(document.elementFromPoint(b.x+b.width/2,b.y+b.height/2));
     }),engine+' '+width+' '+route+' '+locator);
    }
    const key=k=>page.keyboard.press(k);
    await opener.focus();
    await key('Enter');
    const id=initial[0];
    const branch=sidebar.locator('#'+id+'_label > [role=button]');
    const back=sidebar.locator('#'+id+' ~ nav > label > [role=button]');
    const menu=sidebar.locator('#'+id+' ~ nav');
    await focused(back);
    const scroll=await page.evaluate(()=>window.scrollY);
    await key('Escape');
    await focused(branch);
    assert.equal(await page.evaluate(()=>window.scrollY),scroll);
    assert(await branch.evaluate(el=>{
      const box=el.getBoundingClientRect(),list=el.closest('.md-nav__list').getBoundingClientRect();
      return box.top>=list.top-1 && box.bottom<=list.bottom+1;
    }),engine+' '+width+' '+route+' branch clipped');
    const visibility=()=>menu.evaluate(e=>getComputedStyle(e).contentVisibility);
    assert.equal(await visibility(),'hidden');
    await key('Space');
    await focused(back);
    assert.equal(await visibility(),'visible');
    await key('Tab');
    await focused(menu.locator(':scope > ul > li > a[href],:scope > ul > li > label.md-nav__link > [role=button]').first());
    await key('Shift+Tab');
    await focused(back);
    await key('Escape');
    await key('Escape');
    await focused(opener);
    await page.setViewportSize({width:1440,height:900});
    await page.waitForTimeout(450);
    assert.equal(await visibility(),'visible');
    console.log(engine,width,route,'PASS');
    await page.close();
   }
  }finally{await browser.close()}
 }
})().catch(e=>{console.error(e);process.exitCode=1});
