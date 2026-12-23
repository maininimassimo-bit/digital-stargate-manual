// Verify native tab order in the home introduction without activating external links.
const {strict:assert} = require('node:assert');
const playwright = require('playwright');
const base = process.env.DSG_TEST_BASE_URL;
const engine = process.env.DSG_ENGINE || 'chromium';
const selector = '.dsg-hero--home :is(a[href],button:not([hidden]))';

(async () => {
  const browser = await playwright[engine].launch(engine==='chromium' && process.env.DSG_BROWSER_CHANNEL
    ? {channel:process.env.DSG_BROWSER_CHANNEL} : {});
  try {
    for(const width of [320,390]){
      const page=await browser.newPage({viewport:{width,height:844},serviceWorkers:'block'});
      await page.route('**/*',r=>r.request().url().startsWith(base)?r.continue():r.abort());
      await page.goto(base);
      const opener=page.getByRole('button',{name:'Menu di navigazione',exact:true});
      const sidebar=page.locator('.md-sidebar--primary');
      const focused=async locator=>{
        await page.waitForTimeout(500);
        assert(await locator.evaluate(el=>{
          const r=el.getBoundingClientRect();
          return el===document.activeElement && el.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2));
        }),engine+' '+width+' '+locator);
      };
      const key=k=>page.keyboard.press(k);
      const expanded=async (locator,value)=>assert.equal(await locator.getAttribute('aria-expanded'),String(value));
      for(let i=0;i<15 && !await opener.evaluate(e=>e===document.activeElement);i++)await key('Tab');
      await focused(opener);
      await expanded(opener,false);
      await key('Enter');
      const close=sidebar.getByRole('button',{name:/Chiudi menu di navigazione/});
      await focused(close);
      await expanded(opener,true);
      await key('Tab');
      await key('Tab');
      const branch=sidebar.locator('#__nav_2_label > [role=button]');
      await focused(branch);
      await key('Space');
      const back=sidebar.getByRole('button',{name:'Osservatorio - Indietro',exact:true});
      await focused(back);
      await expanded(branch,true);
      await key('Tab');
      await focused(sidebar.locator('#__nav_2 ~ .md-nav a[href$="mission-control/"]').first());
      await key('Shift+Tab');
      await focused(back);
      await key('Escape');
      await focused(branch);
      await expanded(branch,false);
      await key('Enter');
      await focused(back);
      await key('Space');
      await focused(branch);
      await key('Escape');
      await focused(opener);
      await expanded(opener,false);
      await key('Space');
      await focused(close);
      await key('Enter');
      await focused(opener);
      if(width===390){
        await key('Enter');
        await focused(close);
        const outer=sidebar.locator('#__nav_5_label > [role=button]');
        const inner=sidebar.locator('#__nav_5_7_label > [role=button]');
        for(const toggle of [outer,inner]){
          for(let n=0;n<16 && !await toggle.evaluate(el=>el===document.activeElement);n++)await key('Tab');
          await focused(toggle);
          await key('Enter');
          await expanded(toggle,true);
          await page.waitForTimeout(500);
        }
        const up=sidebar.locator('#__nav_5_7 ~ nav > .md-nav__title > [role=button]');
        await focused(up);
        await key('Shift+Tab');
        await focused(sidebar.locator('#__nav_5_7 ~ nav > ul > li > a').last());
        await key('Tab');
        await focused(up);
        for(const toggle of [inner,outer]){
          await key('Escape');
          await focused(toggle);
          await expanded(toggle,false);
        }
        await key('Escape');
        await focused(opener);
        await page.goto(new URL('project/BACKLOG/',base).href);
        await opener.focus();
        await key('Enter');
        await page.waitForTimeout(500);
        const toc=sidebar.locator('label.md-nav__link[for="__toc"] > [role=button]');
        for(let n=0;n<40 && !await toc.evaluate(el=>el===document.activeElement);n++)await key('Shift+Tab');
        await focused(toc);
        await key('Enter');
        const indexBack=sidebar.locator('.md-nav--secondary > label > [role=button]');
        await focused(indexBack);
        await key('Tab');
        await focused(sidebar.locator('.md-nav--secondary > ul > li > a').first());
        await key('Escape');
        await focused(toc);
        await key('Escape');
        await key('Escape');
        await focused(opener);
        console.log(engine,'PASS active page index');
      }
      if(width===320){
        await key('Enter');
        await focused(close);
      }
      await page.setViewportSize({width:1440,height:900});
      await page.waitForFunction(()=>document.querySelector('#__nav_2_label').tabIndex===0);
      assert.equal(await branch.count(),0);
      const logo=page.locator('.md-header a.md-logo');
      await focused(page.locator('.md-header a.dsg-enterprise-nav__brand'));
      assert.equal(await page.locator('#__drawer').isChecked(),false);
      await page.setViewportSize({width,height:844});
      await expanded(opener,false);
      await focused(logo);
      await opener.focus();
      await key('Enter');
      await focused(close);
      await key('Escape');
      await focused(opener);
      console.log(engine,width,'PASS menu keyboard');
      await page.close();
    }
    for(const javaScriptEnabled of [true,false]){
      const page=await browser.newPage({viewport:{width:390,height:844},javaScriptEnabled,serviceWorkers:'block'});
      await page.route('**/*',r=>r.request().url().startsWith(base)?r.continue():r.abort());
      await page.goto(base);
      const sidebar=page.locator('.md-sidebar--primary');
      const branch=sidebar.locator('#__nav_2 ~ .md-nav');
      const state=()=>branch.evaluate(el=>getComputedStyle(el).contentVisibility);
      const supported=await page.evaluate(()=>CSS.supports('content-visibility','hidden'));
      if(supported)assert.equal(await state(),'hidden');
      await page.locator('.md-header__button[for="__drawer"]').click();
      for(const width of [390,320]){
        await page.setViewportSize({width,height:844});
        await page.waitForTimeout(600);
        await sidebar.locator('#__nav_2_label').click();
        const mission=branch.locator('a[href$="mission-control/"]').first();
        await page.waitForTimeout(600);
        // WebKit without scripts can follow the link even with a trial click.
        assert(await mission.evaluate(a=>{
          const rect=a.getBoundingClientRect();
          return a.contains(document.elementFromPoint(rect.x+rect.width/2,rect.y+rect.height/2));
        }));
        if(supported)assert.equal(await state(),'visible');
        assert((await sidebar.ariaSnapshot()).includes('Mission Control'));
        await branch.locator('label.md-nav__title[for="__nav_2"]').click();
        if(supported)assert.equal(await state(),'hidden');
        assert(!(await sidebar.ariaSnapshot()).includes('Mission Control'));
      }
      await page.setViewportSize({width:1440,height:900});
      if(supported)assert.equal(await state(),'visible');
      console.log(engine,'PASS mobile branches, JS',javaScriptEnabled);
      await page.close();
    }
    for (const [width,height] of [[320,256],[640,360],[390,844],[1440,900]]) {
      const page = await browser.newPage({viewport:{width,height},serviceWorkers:'block'});
      await page.route('**/*',route => {
        const req=route.request();
        return req.method()==='GET' && req.url().startsWith(base) ? route.continue() : route.abort();
      });
      await page.goto(base,{waitUntil:'domcontentloaded'});
      await page.waitForFunction(()=>document.querySelector('link[data-dsg-enterprise-navigation]')?.sheet
        && document.querySelector('.dsg-hero--home .dsg-scene__mode')?.hidden===false);
      const controls=page.locator(selector);
      assert.equal(await controls.count(),7);
      const targets = await controls.evaluateAll(items=>items.map(e=>e.getAttribute('href')||'button'));
      assert.deepEqual(targets.map(h=>h.replace(/^\.\//,'')),[
        'mission-control/', 'scientific-session-catalog/',
        'https://digital-stargate-allsky-pocket.vibrantbadge.chatgpt.site/',
        'chapters/01-introduzione/#11-scopo','operations/allsky-pocket-pwa/#installazione-e-prova-su-android',
        'https://digitalstargate.freeddns.it:23232/allsky/','button'
      ]);
      await page.keyboard.press('Tab');
      assert.ok(await page.locator('.md-skip').evaluate(e=>e===document.activeElement));
      await page.keyboard.press('Enter');
      await page.waitForFunction(()=>location.hash && document.getElementById(location.hash.slice(1))?.closest('main'));
      await page.waitForFunction(()=>{
        const target=document.getElementById(location.hash.slice(1));
        const top=target.getBoundingClientRect().top;
        return top>=document.querySelector('.md-header').getBoundingClientRect().bottom-1 && top<innerHeight;
      });
      const order=[];
      for (const key of ['Tab','Shift+Tab']) {
        for (let k=0;k<7;k++) {
          const index = key==='Tab' ? k : 6-k;
          await page.keyboard.press(key);
          await page.waitForTimeout(100);
          await page.waitForFunction(({selector,index})=>{
            const e=document.querySelectorAll(selector)[index];
            if (e!==document.activeElement || !e.matches(':focus-visible')) return false;
            if (getComputedStyle(document.documentElement).scrollBehavior!=='auto') return false;
            return [...e.getClientRects()].every(r=>[.15,.5,.85].every(x=>[.15,.5,.85].every(y=>
              e.contains(document.elementFromPoint(r.x+x*r.width,r.y+y*r.height)))));
          },{selector,index},{timeout:3000}).catch(async err=>{
            const details=await page.evaluate(()=>{
              const el=document.activeElement, r=el.getBoundingClientRect();
              return [el.innerText.slice(0,40),r.y,r.height,document.elementFromPoint(r.x+r.width/2,r.y+r.height/2)?.className];
            });
            console.error({engine,width,key,index,details});
            throw err;
          });
          order.push(index);
        }
        if (key==='Tab') {
          await page.keyboard.press('Tab');
          assert.ok(await page.evaluate(()=>!document.activeElement.closest('.dsg-hero--home')));
        }
      }
      await page.goto(base+'status/',{waitUntil:'domcontentloaded'});
      await page.waitForFunction(()=>document.querySelector('link[data-dsg-enterprise-navigation]')?.sheet
        && document.querySelector('[data-dsg-allsky-mode]')?.hidden===false);
      await page.locator('[data-dsg-allsky-mode]').focus();
      for (const [key,target] of [['Shift+Tab','.dsg-allsky-link'],['Tab','[data-dsg-allsky-mode]']]) {
        await page.keyboard.press(key);
        await page.waitForTimeout(100);
        await page.waitForFunction(target=>{
          const el=document.activeElement;
          const r=el.getBoundingClientRect();
          return el.matches(target+':focus-visible') &&
            el.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2));
        },target,{timeout:3000});
      }
      console.log(JSON.stringify({engine,version:browser.version(),width,height,order,statusRoundTrip:true}));
      await page.close();
    }
  } finally { await browser.close(); }
})().catch(err=>{console.error(err);process.exitCode=1;});
