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
    const writes=[];
    await page.route('**/*',route=>{
      const req=route.request(),url=new URL(req.url());
      if(req.method()!=='GET'){
        writes.push(req.method());
        return route.abort();
      }
      if(url.pathname.endsWith('/photo-ingestion-config.json'))
        return route.fulfill({json:{schemaVersion:'1.0',serviceUrl:'https://photo-test.run.app',deploymentState:'SYNTHETIC_TEST'}});
      if(url.origin==='https://photo-test.run.app'){
        const json=url.pathname==='/health'?{googleClientId:'test.apps.googleusercontent.com',historicalUploadEnabled:true}:{items:[]};
        return route.fulfill({headers:{'access-control-allow-origin':'*'},json});
      }
      return url.origin===base.origin && url.pathname.startsWith(base.pathname)?route.continue():route.abort();
    });
    await page.addInitScript(()=>{
      window.google={accounts:{id:{initialize(o){window.mockLogin=o.callback;},renderButton(){}}}};
    });
    await page.goto(new URL('scientific-photo-upload/',base).href);
    await page.waitForFunction(()=>window.mockLogin);
    await page.evaluate(async()=>{
      await window.mockLogin({credential:'synthetic'});
      window.hashes=0;
      window.sizedFiles=[];
      window.DSGPhotoFileHash={hashFile:async()=>{window.hashes++;return 'a'.repeat(64);}};
    });
    const field=key=>page.locator('[data-photo-'+key+']');
    await field('origin').selectOption('HISTORICAL');
    await field('historical-target').fill('M31');
    await field('provenance').fill('Test locale');
    await field('historical-attest').check();
    await field('title').fill('Bozza');
    await field('date').fill('2026-10-02');
    await field('attest').check();
    const files={original:['xisf','Originale','1 GiB'],preview:['png','Anteprima','32 MiB'],workflow:['js','Workflow','2 MiB']};
    const select=(key,ext,empty=false)=>field(key).setInputFiles({
      name:'private-test.'+ext,mimeType:'application/octet-stream',buffer:Buffer.from(empty?'':'x')
    });
    for(const [key,[ext]] of Object.entries(files))await select(key,ext);
    let count=0;
    for(const [key,[ext,label,limit]] of Object.entries(files)){
      for(const issue of ['vuoto','formato',limit]){
        await select(key,issue==='formato'?'bad':ext,issue==='vuoto');
        if(issue===limit)await field(key).evaluate((input,max)=>window.sizedFiles.push(Object.defineProperty(input.files[0],'size',{value:max+1})),
          {original:1073741824,preview:33554432,workflow:2097152}[key]);
        await page.locator('[data-photo-form] button[type=submit]').click();
        await page.waitForFunction(()=>!document.querySelector('[data-photo-fields]').disabled);
        const status=await field('status').textContent();
        const state=await field(key).evaluate(input=>({
          focused:document.activeElement===input,invalid:input.getAttribute('aria-invalid'),
          hint:document.getElementById(input.getAttribute('aria-describedby'))?.textContent
        }));
        if(!state.focused)console.log(engine,key,issue,status,state);
        assert(status.includes(label)&&status.includes(issue),status);
        assert(!status.includes('private-test'));
        assert(state.focused&&state.invalid==='true'&&state.hint===status);
        assert.equal(await page.evaluate(()=>window.hashes),0);
        await select(key,ext.toUpperCase());
        assert.equal(await field(key).getAttribute('aria-invalid'),null);
        assert.equal(await field(key).getAttribute('aria-describedby'),null);
        assert(!(await field('status').textContent()).includes(issue));
        count++;
      }
    }
    assert.equal(await field('title').inputValue(),'Bozza');
    assert(await field('attest').isChecked());
    // Simulate exact limits without allocating or transferring large files.
    await page.evaluate(()=>{
      for(const [role,size] of Object.entries({original:1073741824,preview:33554432,workflow:2097152})){
        const input=document.querySelector('[data-photo-'+role+']');
        window.sizedFiles.push(Object.defineProperty(input.files[0],'size',{value:size}));
      }
      window.DSGPhotoFileHash.hashFile=async()=>{
        if(++window.hashes===3)throw new Error('Synthetic stop before transfer');
        return 'a'.repeat(64);
      };
    });
    await page.locator('[data-photo-form] button[type=submit]').click();
    await page.getByText('Synthetic stop before transfer',{exact:true}).waitFor();
    assert.equal(await page.evaluate(()=>window.hashes),3);
    assert.deepEqual(writes,[]);
    console.log(engine,count,'PASS');
  } finally {await browser.close();}
})().catch(err=>{console.error(err);process.exitCode=1;});
