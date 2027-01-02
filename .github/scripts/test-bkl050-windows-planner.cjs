const assert=require('node:assert/strict');
const {spawn}=require('node:child_process');
const {chromium,firefox}=require('playwright');
const channel=process.env.DSG_BROWSER_CHANNEL||'chrome';
const base='https://maininimassimo-bit.github.io/digital-stargate-manual/';
assert(/^DSG_BKL050_[0-9a-f]{32}$/.test(process.env.DSG_UIA_DESKTOP||''));
(async()=>{
  assert(['chrome','msedge','firefox'].includes(channel));
  const browser=channel==='firefox'
    ?await firefox.launch({headless:false,firefoxUserPrefs:{'accessibility.force_disabled':-1}})
    :await chromium.launch({channel,headless:false,args:['--force-renderer-accessibility']});
  try{
    const page=await browser.newPage();
    const data=require('../../docs/data/observation-planner-f9-current-night.json');
    const expired=structuredClone(data);
    expired.forecast.runInitialisationUtc=new Date(Date.parse(data.generatedAtUtc)-19*3600000).toISOString();
    let fixture=data;
    await page.clock.setFixedTime(new Date(data.generatedAtUtc));
    await page.route('**/*',r=>{
      const url=r.request().url();
      if(url===base+'data/observation-planner-f9-current-night.json')return r.fulfill({json:fixture});
      return url.startsWith(base)&&r.request().method()==='GET'?r.continue():r.abort();
    });
    await page.goto(base+'observation-planner/');
    await page.locator('#dsg-f9-results').waitFor({state:'attached'});
    const marker='BKL050-'+require('node:crypto').randomUUID();
    await page.evaluate(m=>document.title=m,marker);
    const pause=page.locator('[data-f9-pause]');
    await pause.focus();
    await page.waitForTimeout(900);
    const listener=spawn('python',[require('node:path').join(__dirname,'bkl050-windows-live.py'),marker],{stdio:['ignore','pipe','inherit'],windowsHide:true});
    const lines=[];
    const done=new Promise(resolve=>listener.on('close',resolve));
    require('node:readline').createInterface({input:listener.stdout}).on('line',line=>lines.push(line));
    for(let i=0;i<60&&!lines.length&&listener.exitCode===null;i++)await page.waitForTimeout(100);
    assert.equal(lines.shift(),'ready');
    const notice=page.locator('[role="status"][data-f9-refresh-state]');
    const expected=['Previsione non disponibile.','Previsione disponibile.']
      .map(s=>s+' Verifica ogni 5 minuti a pagina visibile.');
    const states=[], eventCounts=[];
    for(const next of [expired,expired,data]){
      fixture=next;
      const response=page.waitForResponse(r=>r.url()===base+'data/observation-planner-f9-current-night.json');
      await page.evaluate(()=>document.dispatchEvent(new Event('visibilitychange')));
      await (await response).finished();
      await page.waitForTimeout(1200);
      assert(await pause.evaluate(el=>document.activeElement===el));
      assert.equal(await page.locator('#dsg-f9-results').count(),next===data?1:0);
      assert.equal(await notice.innerText(),expected[next===data?1:0]);
      states.push(await notice.innerText());
      eventCounts.push(lines.length);
    }
    assert.equal(await done,0);
    const events=lines.map(v=>JSON.parse(v));
    const messages=[];
    for(const [setting,names] of events){
      assert.equal(setting,1,'Expected polite UIA notifications');
      const text=names.filter(Boolean).join(' ').trim();
      if(text&&messages.at(-1)!==text)messages.push(text);
    }
    const report={channel,version:browser.version(),windows:require('node:os').release(),eventCounts,states,expected,events,messages};
    console.log(JSON.stringify(report));
    assert.equal(eventCounts[1],eventCounts[0],'Repeated failure triggered UIA');
    assert(eventCounts[0]>0 && eventCounts[2]>eventCounts[1],'Missing transition events');
    assert.deepEqual(messages,expected,'Missing or unexpected UIA announcement');
  }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
