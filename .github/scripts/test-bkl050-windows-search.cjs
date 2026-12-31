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
    await page.route('**/*',r=>new URL(r.request().url()).origin===new URL(base).origin?r.continue():r.abort());
    await page.goto(base+'analytics/dashboard/');
    const marker='BKL050-'+require('node:crypto').randomUUID();
    await page.evaluate(m=>document.title=m,marker);
    const search=page.locator('[data-executive-search]');
    await search.focus();
    await page.waitForTimeout(900);
    const listener=spawn('python',[require('node:path').join(__dirname,'bkl050-windows-live.py'),marker],{stdio:['ignore','pipe','inherit'],windowsHide:true});
    const lines=[];
    const done=new Promise(resolve=>listener.on('close',resolve));
    require('node:readline').createInterface({input:listener.stdout}).on('line',line=>lines.push(line));
    for(let i=0;i<60&&!lines.length&&listener.exitCode===null;i++)await page.waitForTimeout(100);
    assert.equal(lines.shift(),'ready');
    const expected=[];
    for(const term of ['absent-123','QUATTRO','']){
      await search.fill(term);
      expected.push(await page.locator('[data-executive-results]').textContent());
      await page.waitForTimeout(1200);
      assert(await search.evaluate(el=>document.activeElement===el));
    }
    assert.equal(await done,0);
    const events=lines.map(v=>JSON.parse(v));
    const messages=[];
    for(const [setting,names] of events){
      assert.equal(setting,1,'Expected polite UIA notifications');
      const text=names.filter(Boolean).join(' ').trim();
      if(text&&messages.at(-1)!==text)messages.push(text);
    }
    const report={channel,version:browser.version(),windows:require('node:os').release(),expected,events,messages};
    console.log(JSON.stringify(report));
    assert.deepEqual(expected,['Nessuna sessione trovata. Modifica o cancella la ricerca.','Sessioni visualizzate: 4','Sessioni visualizzate: 12']);
    assert.deepEqual(messages,expected,'Missing or unexpected UIA announcement');
  }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
