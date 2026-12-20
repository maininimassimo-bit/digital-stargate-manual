// No real identity, files, service writes or external traffic.
const assert=require('node:assert/strict');
const engine=process.env.DSG_ENGINE||'chromium';
const base=new URL(process.env.DSG_TEST_BASE_URL||'http://127.0.0.1:8766/');
(async()=>{
  const browser=await require('playwright')[engine].launch({headless:true,
    ...(process.env.DSG_BROWSER_CHANNEL?{channel:process.env.DSG_BROWSER_CHANNEL}:{})});
  try {
    const page=await browser.newPage({serviceWorkers:'block',viewport:{width:390,height:844}});
    page.setDefaultTimeout(10000);
    const service='https://photo-test.run.app';
    const records=['first','second'].map(uploadId=>({uploadId,title:uploadId,target:'M31',state:'REVIEW',createdAt:'2026-10-02'}));
    const review={...records[0],imageVersionId:'V1',processingDate:'2026-10-02',
      sessionContext:{sessions:[{sessionId:'synthetic'}]},publicationEligible:true,reviewSha256:'a'.repeat(64),
      steps:[{ordinal:1,stepId:'one',processId:'Synthetic',parameters:[{name:'gain',lexicalJson:'42',valueSha256:'b'.repeat(64)}]}]};
    const commits=[];
    const renewals=[];
    let release,seen,conflict;
    await page.route('**/*',route=>{
      const req=route.request(),url=new URL(req.url());
      const json=(body,status=200)=>route.fulfill({status,headers:{'access-control-allow-origin':'*'},json:body});
      if(url.pathname.endsWith('/photo-ingestion-config.json'))
        return json({schemaVersion:'1.0',serviceUrl:service,deploymentState:'SYNTHETIC_TEST'});
      if(url.origin===service){
        if(url.pathname==='/health')return json({googleClientId:'test.apps.googleusercontent.com',historicalUploadEnabled:true});
        if(url.pathname==='/v1/archive'){
          const auth=req.headers().authorization;
          if(auth==='Bearer synthetic-old' || auth==='Bearer synthetic-last')renewals.push(auth);
          return json({items:records});
        }
        if(url.pathname==='/v1/uploads/first/review')return json(review);
        if(url.pathname==='/v1/uploads/second/review')return json({error:'REVIEW_CHANGED'},409);
        if(url.pathname==='/v1/uploads/first/withdraw' && req.method()==='POST'){
          records[0].state='WITHDRAWN';
          return json({state:'WITHDRAWN'});
        }
        if(url.pathname.endsWith('/commit')){
          if(conflict==='expired')return json({error:'FORBIDDEN'},403);
          if(conflict)return json({error:conflict},409);
          commits.push([url.pathname,req.postDataJSON()]);
          release=()=>{
            review.state=req.postDataJSON().publish?'PUBLISHED':'SAVED_PRIVATE';
            if(review.state==='PUBLISHED')review.publishedFields={steps:[{sourceOrdinal:1,processId:'Synthetic',parameters:[]}]};
            records[0].state=review.state;
            return json({state:review.state});
          };
          seen();
          return;
        }
      }
      return req.method()==='GET' && url.origin===base.origin && url.pathname.startsWith(base.pathname)?route.continue():route.abort();
    });
    await page.addInitScript(()=>{window.google={accounts:{id:{initialize(o){window.mockLogin=o.callback;},renderButton(){}}}};});
    await page.clock.install();
    await page.goto(new URL('scientific-photo-upload/',base).href);
    await page.waitForFunction(()=>window.mockLogin);
    await page.evaluate(()=>window.mockLogin({credential:'synthetic'}));
    const field=key=>page.locator('[data-photo-'+key+']');
    const open=async title=>{
      const button=field('archive').locator('article').filter({hasText:title}).getByRole('button',{name:'Apri revisione'});
      await button.focus();
      await page.keyboard.press('Enter');
    };
    await open('first');
    await field('review').waitFor();
    await page.waitForFunction(()=>!document.querySelector('[data-photo-save]').disabled);
    const heading=field('review').locator('h2');
    const focused=await heading.evaluate(e=>document.activeElement===e);
    const step=page.locator('[data-step]');
    const summary=field('steps').locator('summary');
    assert(await step.isChecked());
    await summary.click();
    assert(await step.isChecked());
    await summary.click();
    assert(await step.isChecked());
    await summary.focus();
    await page.keyboard.press('Enter');
    const param=page.locator('[data-param]');
    await field('rights').check();
    assert(await field('publish').isEnabled());
    await param.focus();
    await page.keyboard.press('Space');
    assert.match(await field('public-review').textContent(),/gain: 42/);
    const retained=await field('rights').isChecked();
    const canPublish=await field('publish').isEnabled();
    await field('rights').check();
    await step.uncheck();
    assert(!(await param.isChecked()));
    assert(await param.isDisabled());
    assert(!(await field('rights').isChecked()));
    assert(await field('publish').isDisabled());
    await step.check();
    assert(await param.isEnabled());
    assert(!(await param.isChecked()));
    await field('rights').check();
    await open('second');
    await page.getByText('La revisione è cambiata. Riapri il caricamento prima di confermare.',{exact:true}).waitFor();
    const stale=await field('review').isVisible();
    console.log(engine,JSON.stringify({focused,retained,canPublish,stale}));
    assert.deepEqual({focused,retained,canPublish,stale},{focused:true,retained:false,canPublish:false,stale:false});
    assert.equal(await field('public-review').textContent(),'');
    assert(!(await field('rights').isChecked()));
    await open('first');
    await field('review').waitFor();
    assert(await field('publish').isDisabled());
    await field('rights').check();
    for(const [action,code] of [['publish','REVIEW_CHANGED'],['save','REVIEW_CHANGED'],['publish','PUBLICATION_NOT_ALLOWED']]){
      conflict=code;
      await field(action).click();
      await field('status').filter({hasText:code==='REVIEW_CHANGED'?/Riapri il caricamento/:/pubblicazione richiede/}).waitFor();
      const state={visible:await field('review').isVisible(),rights:await field('rights').isChecked(),
        enabled:await field('publish').isEnabled(),focused:await field('status').evaluate(e=>e===document.activeElement)};
      console.log(engine,action,code,JSON.stringify(state));
      assert.deepEqual(state,{visible:false,rights:false,enabled:false,focused:true});
      assert.equal(await field('public-review').textContent(),'');
      conflict=null;
      await open('first');
      await field('review').waitFor();
      assert(!(await field('rights').isChecked()));
      assert(await field('publish').isDisabled());
      await field('rights').check();
    }
    await field('title').fill('Synthetic draft');
    await field('original').setInputFiles({name:'sample.fit',mimeType:'application/octet-stream',buffer:Buffer.from('test')});
    conflict='expired';
    await field('publish').click();
    await field('status').filter({hasText:/Accesso scaduto/}).waitFor();
    const expired={review:await field('review').isVisible(),rights:await field('rights').isChecked(),
      records:await field('archive').locator('article').count(),locked:await field('title').isDisabled(),
      titleCleared:!(await field('title').inputValue()),files:await field('original').evaluate(e=>e.files.length),
      focused:await field('status').evaluate(e=>e===document.activeElement)};
    console.log(engine,'expired',JSON.stringify(expired));
    assert.deepEqual(expired,{review:false,rights:false,records:0,locked:true,titleCleared:true,files:0,focused:true});
    assert.equal(await field('public-review').textContent(),'');
    assert(await field('new').isHidden());
    conflict=null;
    await page.evaluate(()=>window.mockLogin({credential:'synthetic-renewed'}));
    await field('status').filter({hasText:/Accesso eseguito/}).waitFor();
    assert(await field('title').isEnabled());
    await open('first');
    await field('review').waitFor();
    assert(await field('publish').isDisabled());
    await field('rights').check();
    const commit=async publish=>{
      const started=new Promise((resolve,reject)=>{
        const timer=setTimeout(()=>reject(Error('Missing synthetic commit')),7500);
        seen=()=>{clearTimeout(timer);resolve();};
      });
      await field(publish?'publish':'save').click();
      await started;
      assert(await step.isDisabled());
      assert(await field('rights').isDisabled());
      assert(await field('publish').isDisabled());
      assert(await field('save').isDisabled());
      const [path,body]=commits.at(-1);
      assert.equal(path,'/v1/uploads/first/commit');
      assert.equal(body.publish,publish);
      assert.equal(body.steps.length,publish?1:0);
      if(publish)assert.deepEqual(body.steps[0].parameters,[]);
      if(!publish){
        for(const credential of ['synthetic-old','synthetic-last'])
          await page.evaluate(credential=>window.mockLogin({credential}),credential);
        await page.getByText(/Nuovo accesso in attesa/).waitFor();
        assert.deepEqual(renewals,[]);
      }
      await release();
    };
    await commit(false);
    await field('status').filter({hasText:/salvati privatamente.*Accesso rinnovato/}).waitFor();
    assert.deepEqual(renewals,['Bearer synthetic-last']);
    console.log(engine,'one renewal after private save');
    await page.waitForFunction(()=>!document.querySelector('[data-photo-save]').disabled);
    await commit(true);
    await field('review').waitFor({state:'hidden'});
    await field('archive').getByRole('button',{name:'Ritira pubblicazione'}).waitFor();
    await open('first');
    await field('review').waitFor();
    assert(await step.isDisabled());
    assert(await step.isChecked());
    assert(await field('rights').isHidden());
    assert(await field('publish').isHidden());
    assert(await field('save').isHidden());
    await field('archive').getByRole('button',{name:'Ritira pubblicazione'}).click();
    await field('review').waitFor({state:'hidden'});
    await field('archive').getByText(/Ritirato/).waitFor();
    assert.equal(await field('public-review').textContent(),'');
    assert.equal(commits.length,2);
    records[0].state=review.state='REVIEW';
    delete review.publishedFields;
    const loginFor=(seconds=60)=>page.evaluate(seconds=>{
      const payload=btoa(JSON.stringify({exp:Math.floor(Date.now()/1000)+seconds})).replace(/=+$/,'');
      return window.mockLogin({credential:'synthetic.'+payload+'.test'});
    },seconds);
    await loginFor(180);
    await field('title').fill('Draft before renewal');
    await page.clock.fastForward(61000);
    await page.getByText(/scade entro due minuti/).waitFor();
    await loginFor(300);
    await page.clock.fastForward(121000);
    assert.equal(await field('title').inputValue(),'Draft before renewal');
    assert(await field('title').isEnabled());
    assert(await page.getByText(/scade entro due minuti/).isHidden());
    console.log(engine,'renewed draft preserved');
    for(const mode of ['timer','pageshow','visibilitychange']){
      await loginFor();
      await field('status').filter({hasText:/Accesso eseguito/}).waitFor();
      await page.getByText(/scade entro due minuti/).waitFor();
      await open('first');
      await field('review').waitFor();
      await field('rights').check();
      if(mode==='timer')await page.clock.fastForward(61000);
      else {
        const now=await page.evaluate(()=>Date.now());
        await page.clock.setSystemTime(new Date(now+61000));
        await page.evaluate(name=>(name==='pageshow'?window:document).dispatchEvent(new Event(name)),mode);
      }
      const result={review:await field('review').isVisible(),records:await field('archive').locator('article').count(),
        locked:await field('title').isDisabled(),rights:await field('rights').isChecked()};
      console.log(engine,mode,JSON.stringify(result));
      assert.deepEqual(result,{review:false,records:0,locked:true,rights:false});
      assert.match(await field('status').textContent(),/Accesso scaduto/);
    }
    let deliver;
    let started;
    const pending=new Promise(resolve=>{started=resolve;});
    await page.route(service+'/v1/archive',route=>{
        deliver=()=>route.fulfill({headers:{'access-control-allow-origin':'*'},json:{items:records}});
        started();
    },{times:1});
    const lateLogin=loginFor();
    await pending;
    await page.clock.fastForward(61000);
    await deliver();
    await lateLogin;
    await page.waitForFunction(()=>!document.querySelector('[data-photo-new]').disabled);
    assert.equal(await field('archive').locator('article').count(),0);
    assert(await field('title').isDisabled());
    assert.match(await field('status').textContent(),/Accesso scaduto/);
    console.log(engine,'late archive ignored');
    await loginFor();
    await field('status').filter({hasText:/Accesso eseguito/}).waitFor();
    assert(await field('title').isEnabled());
    assert.equal(commits.length,2);
    console.log(engine,'PASS');
  }finally{await browser.close();}
})().catch(err=>{console.error(err);process.exitCode=1;});
