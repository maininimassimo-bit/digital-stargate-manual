const assert=require('node:assert/strict');
const {createHash,randomBytes}=require('node:crypto');
const fs=require('node:fs'), path=require('node:path'), http=require('node:http');
const {spawn}=require('node:child_process');
const {chromium}=require('playwright');
const {SHA256}=require('../../docs/javascripts/photo-file-hash.js');
for(const length of [0,1,55,56,63,64,65,127,128,1000,4194305]){
  const bytes=randomBytes(length), expected=createHash('sha256').update(bytes).digest('hex');
  for(const size of [1,63,127,4194304]){
    if(length>100000 && size<127)continue;
    const hash=new SHA256();for(let i=0;i<bytes.length;i+=size)hash.update(bytes.subarray(i,i+size));assert.equal(hash.finish(),expected,`SHA256 size ${length} chunk ${size}`);
  }
}
(async()=>{
  const root=path.resolve(process.env.DSG_TEST_SITE || 'site');let child,browser,server;
  try{
    server=http.createServer((req,res)=>{try{let file=path.resolve(root,'.'+decodeURIComponent(new URL(req.url,'http://localhost').pathname));if(!file.startsWith(root+path.sep))throw Error();if(fs.statSync(file).isDirectory())file=path.join(file,'index.html');const types={'.html':'text/html','.js':'text/javascript','.json':'application/json','.css':'text/css','.svg':'image/svg+xml'};res.setHeader('Content-Type',types[path.extname(file)]||'application/octet-stream');fs.createReadStream(file).pipe(res);}catch{res.writeHead(404);res.end();}});
    await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));const origin=`http://127.0.0.1:${server.address().port}`;
    child=spawn(process.env.DSG_TEST_PYTHON || 'python',['.github/scripts/run-photo-ingestion-test-server.py'],{env:{...process.env,DSG_TEST_ORIGIN:origin},stdio:['ignore','pipe','pipe']});let stderr='';child.stderr.on('data',chunk=>stderr+=chunk);
    const fixture=await new Promise((resolve,reject)=>{let output='';const timer=setTimeout(()=>reject(Error('HTTP test server timed out: '+stderr)),15000);child.on('exit',code=>reject(Error('HTTP fixture exited '+code+stderr)));child.stdout.on('data',chunk=>{output+=chunk;if(output.includes('\n')){clearTimeout(timer);resolve(JSON.parse(output.split('\n')[0]));}});});
    const local=`http://127.0.0.1:${fixture.port}`;
    assert.equal((await (await fetch(local+'/health')).json()).workflowImporterVersion,'1.2');
    const unauthenticated=await fetch(local+'/v1/uploads',{method:'POST',headers:{Origin:origin,'Content-Type':'application/json'},body:'{}'});assert.equal(unauthenticated.status,403);
    const badOrigin=await fetch(local+'/v1/uploads',{method:'POST',headers:{Origin:'https://attacker.example',Authorization:'Bearer synthetic-owner-token','Content-Type':'application/json'},body:'{}'});assert.equal(badOrigin.status,403);
    browser=await chromium.launch({headless:true,...(process.env.DSG_BROWSER_CHANNEL?{channel:process.env.DSG_BROWSER_CHANNEL}:{})});
    const page=await browser.newPage(),errors=[];page.on('pageerror',error=>errors.push(error.message));
    await page.route('**/*',route=>new URL(route.request().url()).origin===origin?route.continue():route.abort());
    await page.route('**/photo-ingestion-config.json',route=>route.fulfill({json:{schemaVersion:'1.0',serviceUrl:'https://photo-test.run.app',deploymentState:'SYNTHETIC_TEST'}}));
    let holdChunk,releaseChunk;
    let interruptResume=false,interrupted=false;const chunkWrites=[],createRequests=[];
    await page.route('https://photo-test.run.app/**',async route=>{
      const request=route.request(),headers={...request.headers(),origin};delete headers.host;
      const pathname=new URL(request.url()).pathname;
      if(request.method()==='POST' && pathname==='/v1/uploads')createRequests.push(JSON.parse(request.postData()));
      if(request.method()==='PUT'){
        if(interruptResume && !interrupted && pathname.endsWith('/original/1')){interrupted=true;await route.abort();return;}
        chunkWrites.push(pathname);
      }
      const response=await fetch(local+new URL(request.url()).pathname,{method:request.method(),headers,body:['GET','HEAD'].includes(request.method())?undefined:request.postDataBuffer()});
      if(holdChunk && pathname===holdChunk && request.method()==='PUT' && response.ok){
        holdChunk=null;
        await new Promise(resolve=>{releaseChunk=resolve;});
      }
      await route.fulfill({status:response.status,headers:Object.fromEntries(response.headers),body:Buffer.from(await response.arrayBuffer())});
    });
    await page.route('https://accounts.google.com/gsi/client',route=>route.fulfill({contentType:'text/javascript',body:`window.google={accounts:{id:{initialize(value){window.testSignIn=value.callback;},renderButton(host){const button=document.createElement('button');button.textContent='Synthetic owner login';button.addEventListener('click',()=>window.testSignIn({credential:'synthetic-owner-token'}));host.append(button);}}}};`}));
    const catalog=JSON.parse(fs.readFileSync('docs/data/scientific-session-catalog.json'));const session=catalog.sessions[0];
    await page.goto(`${origin}/scientific-photo-upload/?sessionId=${encodeURIComponent(session.sessionId)}`);
    await page.getByText('Synthetic owner login',{exact:true}).click();try{await page.waitForFunction(()=>!document.querySelector('[data-photo-fields]').disabled);}catch(error){throw Error(error.message+' status: '+await page.locator('[data-photo-status]').textContent()+' errors: '+errors.join(';'));}
    assert.equal(await page.locator('[data-photo-sessions] input:checked').inputValue(),session.sessionId);
    await page.locator('[data-photo-title]').fill('Synthetic image <script>private</script>');await page.locator('[data-photo-date]').fill('2026-10-02');
    await page.locator('[data-photo-original]').setInputFiles({name:'synthetic.xisf',mimeType:'application/octet-stream',buffer:Buffer.from('XISF0100synthetic original')});
    await page.locator('[data-photo-preview]').setInputFiles({name:'synthetic.png',mimeType:'image/png',buffer:Buffer.from(fixture.preview,'base64')});
    await page.locator('[data-photo-workflow]').setInputFiles({name:'synthetic.js',mimeType:'text/plain',buffer:Buffer.from('var P = new PixelMath; P.expression = "private-path"; P.n = 0.25;')});
    await page.locator('[data-photo-attest]').check();await page.getByRole('button',{name:'Carica e verifica',exact:true}).focus();await page.keyboard.press('Enter');
    await page.locator('[data-photo-review]').waitFor({state:'visible'});await page.waitForFunction(()=>!document.querySelector('[data-photo-save]').disabled);
    assert.equal(await page.locator('[data-photo-steps] input[data-param]:checked').count(),0);
    assert.equal(await page.locator('[data-photo-review-image]').evaluate(image=>image.complete&&image.naturalWidth>0),true);
    await page.locator('[data-photo-save]').click();await page.getByText('Immagine e workflow salvati privatamente.',{exact:true}).waitFor();
    assert.equal((await (await fetch(local+'/v1/gallery')).json()).records.length,0);
    await page.locator('[data-photo-rights]').check();await page.locator('[data-photo-publish]').click();await page.getByText('Immagine e workflow pubblicati.',{exact:true}).waitFor();
    const collection=await (await fetch(local+'/v1/gallery')).json();assert.equal(collection.records.length,1);assert.equal(collection.records[0].steps[0].parameters.length,0);assert.equal(collection.records[0].validUntil,null);
    const previewUrl=collection.records[0].previewUrl;
    await page.goto(origin+'/scientific-image-gallery/');await page.locator('[data-session-photo-gallery] article').waitFor();
    assert.equal(await page.locator('[data-session-photo-gallery] article').count(),1);assert.equal(await page.locator('[data-session-photo-gallery] script').count(),0);
    assert.equal(await page.locator('[data-bkl034-gallery]').count(),0);
    await page.evaluate(()=>{const RealDate=Date;window.Date=class extends RealDate{constructor(...args){super(...(args.length?args:[RealDate.now()+2*86400000]));}static now(){return RealDate.now()+2*86400000;}};});await page.locator('[data-gallery-reset]').click();await page.locator('[data-session-photo-gallery] article').waitFor();
    await page.evaluate(()=>document.body.setAttribute('data-md-color-scheme','slate'));
    if(process.env.DSG_TEST_OUTPUT)await page.screenshot({path:path.join(process.env.DSG_TEST_OUTPUT,'photo-ingestion-gallery-synthetic.png'),fullPage:true});
    await page.setViewportSize({width:390,height:844});assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
    await page.goto(origin+'/scientific-photo-upload/');await page.getByText('Synthetic owner login',{exact:true}).click();await page.getByRole('button',{name:'Ritira pubblicazione',exact:true}).click();await page.getByText('Pubblicazione ritirata. I file privati restano conservati.',{exact:true}).waitFor();
    assert.equal((await (await fetch(local+'/v1/gallery')).json()).records.length,0);
    assert.equal((await fetch(local+new URL(previewUrl).pathname)).status,400);
    await page.goto(origin+'/scientific-image-gallery/');await page.getByText('Nessuna immagine ancora pubblicata.',{exact:true}).waitFor();
    // A stopped multi-chunk upload must preserve its exact request across a
    // reload even when the current catalogue removes/reorders the selection.
    await page.goto(`${origin}/scientific-photo-upload/?sessionId=${encodeURIComponent(session.sessionId)}`);
    await page.getByText('Synthetic owner login',{exact:true}).click();await page.waitForFunction(()=>!document.querySelector('[data-photo-fields]').disabled);
    await page.locator('[data-photo-title]').fill('Frozen resume title');await page.locator('[data-photo-date]').fill('2026-10-01');
    const original=Buffer.alloc(4194304+128,7);original.write('XISF0100');
    const selectFiles=async bytes=>{
      await page.locator('[data-photo-original]').setInputFiles({name:'resume.xisf',mimeType:'application/octet-stream',buffer:bytes});
      await page.locator('[data-photo-preview]').setInputFiles({name:'resume.png',mimeType:'image/png',buffer:Buffer.from(fixture.preview,'base64')});
      await page.locator('[data-photo-workflow]').setInputFiles({name:'resume.js',mimeType:'text/plain',buffer:Buffer.from('var P = new PixelMath; P.expression = "resume-private";')});
    };
    await selectFiles(original);await page.locator('[data-photo-attest]').check();interruptResume=true;
    await page.getByRole('button',{name:'Carica e verifica',exact:true}).click();
    try{await page.waitForFunction(()=>!document.querySelector('[data-photo-fields]').disabled && document.querySelector('[data-photo-progress]').value>0);}catch(error){throw Error(error.message+' resume status: '+await page.locator('[data-photo-status]').textContent()+' writes: '+JSON.stringify(chunkWrites)+' interrupted: '+interrupted);}
    assert.equal(interrupted,true);const frozen=createRequests.at(-1);
    const pending=await page.evaluate(()=>JSON.parse(sessionStorage.getItem('dsg-photo-upload-v1')));
    const changedCatalog={...catalog,sessions:catalog.sessions.filter(s=>s.sessionId!==session.sessionId).reverse()};
    const changedRaw=Buffer.from(JSON.stringify(changedCatalog));
    assert.equal((await fetch(local+'/synthetic/catalog',{method:'POST',body:changedRaw})).status,204);
    await page.route('**/scientific-session-catalog.json',route=>route.fulfill({contentType:'application/json',body:changedRaw}));
    await page.reload();await page.getByText('Synthetic owner login',{exact:true}).click();
    await page.waitForFunction(()=>!document.querySelector('[data-photo-fields]').disabled);
    assert.equal(await page.locator('[data-photo-title]').inputValue(),'Frozen resume title');assert.equal(await page.locator('[data-photo-title]').isDisabled(),true);
    assert.equal(await page.locator('[data-photo-date]').inputValue(),'2026-10-01');
    assert.equal(await page.locator('[data-photo-sessions] input:checked').inputValue(),session.sessionId);
    assert.equal(await page.locator('[data-photo-sessions] input:checked').isDisabled(),true);
    await page.route('https://photo-test.run.app/v1/archive',route=>route.fulfill({
      status:403,headers:{'access-control-allow-origin':origin},json:{error:'FORBIDDEN'}
    }),{times:1});
    await page.getByText('Synthetic owner login',{exact:true}).click();
    await page.locator('[data-photo-status]').filter({hasText:/Accesso scaduto/}).waitFor();
    assert.equal(await page.locator('[data-photo-title]').inputValue(),'');
    assert.equal(await page.locator('[data-photo-fields]').evaluate(e=>e.disabled),true);
    assert(await page.locator('[data-photo-original]').isDisabled());
    assert.deepEqual(await page.evaluate(()=>JSON.parse(sessionStorage.getItem('dsg-photo-upload-v1'))),pending);
    await page.getByText('Synthetic owner login',{exact:true}).click();
    await page.waitForFunction(()=>!document.querySelector('[data-photo-fields]').disabled);
    assert.equal(await page.locator('[data-photo-title]').inputValue(),'Frozen resume title');
    assert.equal(await page.locator('[data-photo-sessions] input:checked').inputValue(),session.sessionId);
    const modified=Buffer.from(original);modified[modified.length-1]^=1;await selectFiles(modified);
    const beforeMismatch=createRequests.length;await page.getByRole('button',{name:'Carica e verifica',exact:true}).click();
    await page.getByText('Questa ripresa richiede gli stessi tre file. Per caricare file diversi, inizia un nuovo caricamento.',{exact:true}).waitFor();
    assert.equal(createRequests.length,beforeMismatch);
    // Let the local server accept the second chunk, but withhold its receipt.
    await page.clock.install({time:new Date('2030-01-01T00:00:00Z')});
    await page.evaluate(()=>window.testSignIn({credential:'synthetic.eyJleHAiOjE4OTM0NTYwNjB9.test'}));
    await page.getByText(/scade entro due minuti/).waitFor();
    holdChunk='/v1/uploads/'+pending.uploadId+'/original/1';
    await selectFiles(original);
    await page.getByRole('button',{name:'Carica e verifica',exact:true}).click();
    for(let i=0;i<200 && !releaseChunk;i++)await new Promise(resolve=>setTimeout(resolve,50));
    assert(releaseChunk);
    const writesAtExpiry=chunkWrites.length;
    await page.clock.fastForward(61000);
    await page.locator('[data-photo-status]').filter({hasText:/Accesso scaduto/}).waitFor();
    assert.equal(await page.locator('[data-photo-original]').evaluate(e=>e.files.length),0);
    assert.equal(await page.locator('[data-photo-archive] article').count(),0);
    await page.getByText('Synthetic owner login',{exact:true}).click();
    await page.getByText(/Nuovo accesso in attesa/).waitFor();
    releaseChunk();
    await page.waitForFunction(()=>!document.querySelector('[data-photo-new]').disabled);
    await page.clock.setSystemTime(new Date());
    const recovered=await page.locator('[data-photo-title]').inputValue()==='Frozen resume title';
    console.log('Delayed receipt',JSON.stringify({recovered,extraWrites:chunkWrites.length-writesAtExpiry}));
    assert(recovered);
    assert.equal(createRequests.length,beforeMismatch+1);
    assert.equal(chunkWrites.length,writesAtExpiry);
    assert.deepEqual(await page.evaluate(()=>JSON.parse(sessionStorage.getItem('dsg-photo-upload-v1'))),pending);
    assert.equal(await page.locator('[data-photo-original]').evaluate(e=>e.files.length),0);
    await selectFiles(original);await page.getByRole('button',{name:'Carica e verifica',exact:true}).click();
    await page.locator('[data-photo-review]').waitFor({state:'visible'});await page.waitForFunction(()=>!document.querySelector('[data-photo-save]').disabled);
    assert.deepEqual(createRequests.at(-1),frozen);
    assert.equal(chunkWrites.filter(p=>p===`/v1/uploads/${pending.uploadId}/original/0`).length,1);
    assert.equal(chunkWrites.filter(p=>p===`/v1/uploads/${pending.uploadId}/original/1`).length,1);
    assert.ok((await page.locator('[data-photo-summary]').textContent()).includes(session.sessionId));
    await page.locator('[data-photo-save]').click();await page.getByText('Immagine e workflow salvati privatamente.',{exact:true}).waitFor();
    // Historical provenance freezes independently of the catalogue and survives
    // an interrupted upload plus an unavailable browser catalogue on reload.
    await page.getByRole('button',{name:'Inizia un nuovo caricamento',exact:true}).click();
    await page.locator('[data-photo-origin]').selectOption('HISTORICAL');
    await page.locator('[data-photo-historical-target]').fill('M31');
    await page.locator('[data-photo-provenance]').fill('Private historical source <img src=x onerror=alert(1)>');
    await page.locator('[data-photo-title]').fill('Synthetic historical M31');
    await page.locator('[data-photo-date]').fill('2026-10-06');
    await selectFiles(original);await page.locator('[data-photo-attest]').check();
    const missingDeclaration=createRequests.length;
    await page.getByRole('button',{name:'Carica e verifica',exact:true}).click();
    assert.equal(createRequests.length,missingDeclaration);
    await page.locator('[data-photo-historical-attest]').check();
    interruptResume=true;interrupted=false;
    await page.getByRole('button',{name:'Carica e verifica',exact:true}).click();
    await page.waitForFunction(()=>!document.querySelector('[data-photo-fields]').disabled && document.querySelector('[data-photo-progress]').value>0);
    assert.equal(interrupted,true);const historicalFrozen=createRequests.at(-1);
    assert.deepEqual(historicalFrozen.sessionIds,[]);assert.equal(historicalFrozen.catalogSha256,null);
    const historicalPending=await page.evaluate(()=>JSON.parse(sessionStorage.getItem('dsg-photo-upload-v1')));
    await page.route('**/scientific-session-catalog.json',route=>route.fulfill({status:503,body:'Unavailable'}));
    await page.reload();await page.getByText('Synthetic owner login',{exact:true}).click();
    await page.waitForFunction(()=>!document.querySelector('[data-photo-fields]').disabled);
    assert.equal(await page.locator('[data-photo-origin]').inputValue(),'HISTORICAL');
    assert.equal(await page.locator('[data-photo-origin]').isDisabled(),true);
    assert.equal(await page.locator('[data-photo-historical-target]').inputValue(),'M31');
    assert.equal(await page.locator('[data-photo-provenance]').inputValue(),historicalFrozen.historicalSource.provenance);
    assert.equal(await page.locator('[data-photo-provenance]').isDisabled(),true);
    assert.equal(await page.locator('[data-photo-sessions] input').count(),0);
    await selectFiles(original);await page.getByRole('button',{name:'Carica e verifica',exact:true}).click();
    await page.locator('[data-photo-review]').waitFor({state:'visible'});await page.waitForFunction(()=>!document.querySelector('[data-photo-save]').disabled);
    assert.deepEqual(createRequests.at(-1),historicalFrozen);
    assert.equal(chunkWrites.filter(p=>p===`/v1/uploads/${historicalPending.uploadId}/original/0`).length,1);
    assert.equal(chunkWrites.filter(p=>p===`/v1/uploads/${historicalPending.uploadId}/original/1`).length,1);
    assert.ok((await page.locator('[data-photo-summary]').textContent()).includes('sessioni non importate'));
    assert.ok(!(await page.locator('[data-photo-public-review]').textContent()).includes('Private historical'));
    assert.equal(await page.locator('[data-photo-summary] img').count(),0);
    await page.locator('[data-photo-rights]').check();await page.locator('[data-photo-publish]').click();
    await page.getByText('Immagine e workflow pubblicati.',{exact:true}).waitFor();
    const historicalRecord=(await (await fetch(local+'/v1/gallery')).json()).records[0];
    assert.equal(historicalRecord.associationEvidence,'HISTORICAL_OWNER_DECLARATION');
    assert.deepEqual(historicalRecord.sessionIds,[]);assert.equal(historicalRecord.target,'M31');
    assert.ok(!JSON.stringify(historicalRecord).includes('Private historical'));
    await page.goto(origin+'/scientific-image-gallery/');await page.locator('[data-session-photo-gallery] article').waitFor();
    assert.ok((await page.locator('[data-session-photo-gallery] article').textContent()).includes('Riprese storiche'));
    assert.equal(await page.locator('[data-session-photo-gallery] article a[href*="sessionId="]').count(),0);
    if(process.env.DSG_TEST_OUTPUT)await page.screenshot({path:path.join(process.env.DSG_TEST_OUTPUT,'photo-ingestion-historical-synthetic.png'),fullPage:true});
    for(const invalid of [historicalRecord.associationEvidence==='HISTORICAL_OWNER_DECLARATION' && {...historicalRecord,sessionIds:['invented-session']},
                          {...historicalRecord,associationEvidence:'OWNER_DECLARED'}]){
      await page.route('https://photo-test.run.app/v1/gallery',route=>route.fulfill({json:{...collection,records:[invalid]}}));
      await page.reload();await page.getByText('Archivio delle sessioni non ancora disponibile. Le immagini già pubblicate con workflow sono consultabili qui sotto.',{exact:true}).waitFor();
      assert.equal(await page.locator('[data-session-photo-gallery] article').count(),0);
      await page.unroute('https://photo-test.run.app/v1/gallery');
    }
    await page.goto(origin+'/scientific-photo-upload/');await page.getByText('Synthetic owner login',{exact:true}).click();
    await page.getByRole('button',{name:'Ritira pubblicazione',exact:true}).click();
    await page.getByText('Pubblicazione ritirata. I file privati restano conservati.',{exact:true}).waitFor();
    assert.equal((await (await fetch(local+'/v1/gallery')).json()).records.length,0);
    // A staged activation permits only the real login/readonly archive check.
    await page.route('**/photo-ingestion-config.json',route=>route.fulfill({json:{schemaVersion:'1.0',serviceUrl:'https://photo-test.run.app',deploymentState:'OWNER_LOGIN_OAT_PENDING'}}));
    const beforePreflight=createRequests.length,writesBeforePreflight=chunkWrites.length;
    await page.goto(origin+'/scientific-photo-upload/');await page.getByText('Synthetic owner login',{exact:true}).click();
    await page.getByText('Accesso Owner verificato. Caricamento in attesa dell’ultima verifica.',{exact:true}).waitFor();
    assert.equal(await page.getByRole('button',{name:'Carica e verifica',exact:true}).isDisabled(),true);
    for(const button of await page.locator('[data-photo-archive] button').all())assert.equal(await button.isDisabled(),true);
    assert.equal(createRequests.length,beforePreflight);assert.equal(chunkWrites.length,writesBeforePreflight);
    const nojs=await browser.newContext({javaScriptEnabled:false});const staticPage=await nojs.newPage();await staticPage.goto(origin+'/scientific-photo-upload/');assert.equal(await staticPage.getByRole('button',{name:'Carica e verifica',exact:true}).isDisabled(),true);await nojs.close();
    assert.deepEqual(errors,[]);console.log('Photo ingestion PASS: SHA256, owner/origin gates, real synthetic HTTP upload, frozen resume after 403 and catalogue removal/reorder, file mismatch rejection, private save, minimization, publication, mobile, XSS, withdrawal.');
  }finally{await browser?.close();child?.kill();if(server)await new Promise(resolve=>server.close(resolve));}
})().catch(error=>{console.error(error);process.exitCode=1;});
