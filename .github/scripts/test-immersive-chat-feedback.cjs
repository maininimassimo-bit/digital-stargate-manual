// Exercise the compiled page without authentication or live gateway traffic.
const assert = require('node:assert/strict');
const engine = process.env.DSG_ENGINE || 'chromium';
const base = new URL(process.env.DSG_TEST_BASE_URL || 'http://127.0.0.1:8766/');
(async()=>{
  const browser = await require('playwright')[engine].launch({headless:true,
    ...(process.env.DSG_BROWSER_CHANNEL ? {channel:process.env.DSG_BROWSER_CHANNEL} : {})});
  try {
    const page = await browser.newPage({serviceWorkers:'block',viewport:{width:390,height:844}});
    page.setDefaultTimeout(7500);
    const requests=[];
    let acknowledge;
    const intercept=()=>new Promise((resolve,reject)=>{
      const timer=setTimeout(()=>reject(Error('Missing synthetic request')),7500);
      acknowledge=request=>{clearTimeout(timer);resolve(request);};
    });
    await page.route('**/*',r=>{
      const url = new URL(r.request().url());
      if(url.pathname==='/v1/bkl042-chat' && r.request().method()==='POST'){
        requests.push(r);
        acknowledge(r.request());
        return;
      }
      if(url.origin===base.origin && url.pathname.startsWith(base.pathname)) return r.continue();
      return r.abort();
    });
    await page.addInitScript(()=>{ window.google={accounts:{id:{initialize(){},renderButton(){}}}}; });
    await page.goto(new URL('bkl042-chat/',base).href);
    const input=page.getByRole('textbox',{name:'Domanda',exact:true});
    const send=page.getByRole('button',{name:'Invia ad IA'});
    const status=page.locator('#bkl042-chat-auth-status');
    const login=()=>page.evaluate(()=>window.handleBkl042GoogleCredential({credential:'synthetic'}));
    const reply=async (index,code,json)=>{
      assert.equal(requests.length,index+1);
      await requests[index].fulfill({status:code,json,headers:{'access-control-allow-origin':'*'}});
    };
    await input.fill('Prima domanda');
    assert(await send.isDisabled());
    await login();
    const first=intercept();
    await send.focus();
    await page.keyboard.press('Enter');
    await first;
    await page.waitForFunction(()=>document.querySelector('#bkl042-chat-auth-status').textContent.includes('in corso'));
    const focused=await send.evaluate(e=>document.activeElement===e);
    await input.fill('Seconda domanda');
    console.log(engine,JSON.stringify({role:await status.getAttribute('role'),focused,blocked:await send.isDisabled()}));
    assert(await send.isDisabled());
    assert(focused);
    assert.equal(await status.getAttribute('role'),'status');
    assert.equal(await status.getAttribute('aria-atomic'),'true');
    assert.match(await status.ariaSnapshot(),/status/);
    if(engine==='chromium'){
      const cdp=await page.context().newCDPSession(page);
      const {nodes}=await cdp.send('Accessibility.getFullAXTree');
      const live=nodes.find(n=>n.role.value==='status' && n.childIds?.some(id=>
        nodes.some(child=>child.nodeId===id && child.name?.value.includes('in corso'))));
      assert(live?.properties.some(p=>p.name==='live' && p.value.value==='polite'));
      assert(live.properties.some(p=>p.name==='atomic' && p.value.value===true));
      await cdp.detach();
    }
    assert.match(await input.getAttribute('aria-describedby'),/bkl042-chat-help/);
    await send.evaluate(e=>e.click());
    await reply(0,503,{error:'SOURCE_UNAVAILABLE'});
    await page.waitForFunction(()=>document.querySelector('#bkl042-chat-auth-status').textContent.includes('fonte documentale'));
    assert.equal(requests.length,1);
    assert.equal(await input.inputValue(),'Seconda domanda');
    assert(await input.evaluate(e=>document.activeElement===e));
    assert(await send.isEnabled());
    const next=async (code,body,phrase)=>{
      const pending=intercept();
      const index=requests.length;
      await send.click();
      const request=await pending;
      assert.equal(request.postDataJSON().question,'Seconda domanda');
      await reply(index,code,body);
      await page.waitForFunction(text=>document.querySelector('#bkl042-chat-auth-status').textContent.includes(text),phrase);
    };
    await next(401,{error:'INVALID_GOOGLE_ID_TOKEN'},'Accedi nuovamente');
    assert(await send.isDisabled());
    await login();
    await next(200,{answer:'Risposta sintetica',state:'ANSWERED'},'ricevuta');
    assert.match(await page.locator('#bkl042-chat-answer').innerText(),/Risposta sintetica/);
    const fourth=intercept();
    await send.click();
    await fourth;
    await input.fill('Bozza');
    await reply(3,200,{answer:'Risposta alla precedente',state:'ANSWERED'});
    await page.waitForFunction(()=>document.querySelector('#bkl042-chat-auth-status').textContent.includes('domanda precedente'));
    assert.equal(await input.inputValue(),'Bozza');
    assert(await input.evaluate(e=>document.activeElement===e));
    const fifth=intercept();
    await send.click();
    await fifth;
    await page.evaluate(()=>window.handleBkl042GoogleCredential({credential:'synthetic-replacement'}));
    assert(await send.isDisabled());
    await reply(4,200,{answer:'Obsolete response',state:'ANSWERED'});
    await page.waitForFunction(()=>document.querySelector('#bkl042-chat-live').getAttribute('aria-disabled')==='false');
    assert.equal(await page.locator('#bkl042-chat-answer').textContent(),'');
    assert.match(await status.textContent(),/Credenziale Google ricevuta/);
    assert.equal(await input.inputValue(),'Bozza');
    await input.fill('   ');
    assert(await send.isDisabled());
    assert.equal(requests.length,5);
    console.log(engine,'PASS');
  } finally {await browser.close();}
})().catch(err=>{console.error(err);process.exitCode=1;});
