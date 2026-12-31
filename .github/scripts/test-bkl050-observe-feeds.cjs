'use strict';
const assert=require('node:assert/strict');
const http=require('node:http');
const observe=require('./bkl050-observe-feeds.cjs');

(async()=>{
  const counts=[];
  let mode='ok';
  const receipts={schemaVersion:'1.0',kind:'SESSION_PACKAGE_TRANSFER_PROJECTION',authority:'projection',
    scope:'SESSION_DOCUMENT_PACKAGE',records:[{sessionId:'2024-02-29_2024-03-01',state:'INCOMPLETE',
      scope:'SESSION_DOCUMENT_PACKAGE',fileCount:7,verifiedFileCount:0,
      manifestRef:'data/sessions/2024/02/2024-02-29_2024-03-01/manifest.json'}]};
  const server=http.createServer((req,res)=>{
    counts.push(req.url);
    if(req.url==='/data/session-package-transfer.json'){
      const published=structuredClone(receipts);
      if(mode==='omitted')published.records=[];
      if(mode==='duplicateReceipt')published.records.push(published.records[0]);
      if(mode==='stale')Object.assign(published.records[0],{state:'VERIFIED',verifiedFileCount:7});
      if(mode==='extra')published.private='private';
      if(mode==='offline')return res.writeHead(503).end('private');
      if(mode==='corrupt')return res.end(Buffer.from([0xff]));
      if(mode==='redirectReceipt')return res.writeHead(302,{Location:'/private'}).end();
      return res.end(JSON.stringify(published));
    }
    const target=req.url.endsWith('home-session-summary.json')?'summary':req.url.includes('catalog')?'catalog':'latest';
    const sessionId='2024-02-29_2024-03-01';
    const targetName=mode==='unicode'?'Manciano \u00b0 \ufffd':'private';
    const session={sessionId,target:targetName};
    const latest={schema_version:'1.2',session_id:sessionId,metrics:{},target:{name:targetName}};
    const catalog={schemaVersion:'1.5',catalogStatus:'VERSIONED_ANALYTICS_PROJECTION',sessions:[{...session,observationDate:'2024-02-29'}]};
    if(mode==='undated')delete catalog.sessions[0].observationDate;
    if(mode==='wrongDate')catalog.sessions[0].observationDate='2024-03-01';
    if(mode==='laterMismatch')catalog.sessions.push({...session,sessionId:'2024-03-02_2024-03-03',observationDate:'2024-03-01'});
    const summary={sessions:[session]};
    if(mode==='empty')return res.end('{}');
    if(mode==='swapped')return res.end(JSON.stringify({latest:summary,catalog:latest,summary:catalog}[target]));
    if(mode==='duplicate')catalog.sessions.push({...catalog.sessions[0]});
    if(mode==='version')latest.schema_version='1.1';
    if(mode==='authority')catalog.catalogStatus='AUTHORITATIVE';
    if(mode==='metrics')latest.metrics=[];
    if(mode==='missing')summary.sessions=[];
    if(mode==='calendar')latest.session_id='2026-02-29_2026-03-01';
    if(mode==='reversed')summary.sessions=[{sessionId:'2026-12-01_2026-11-30'}];
    if(mode==='damaged'){
      const bad=target==='latest'?[0xff]:target==='catalog'?[0xc3]:[0xed,0xa0,0x80];
      return res.end(Buffer.concat([Buffer.from('{"value":"private'),Buffer.from(bad),Buffer.from('"}')]));
    }
    if(mode==='mixed'){
      if(target==='latest')return res.writeHead(503,{'X-Cache':'private',Age:'9999999999','Retry-After':'Wed, 21 Oct 2015 07:28:00 GMT'}).end('private');
      if(target==='catalog')return res.end('not json private');
      return res.end('null');
    }
    if(mode==='redirect' && target==='catalog')return res.writeHead(302,{Location:'/private'}).end();
    if(mode==='disconnect' && target==='latest')return req.socket.destroy();
    if(mode==='summary' && target==='summary')return res.writeHead(503,{'X-Cache':'miss',Age:'0','Retry-After':'120',Via:'private','X-GitHub-Request-Id':'private'}).end();
    res.end(JSON.stringify({latest,catalog,summary}[target]));
  });
  await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
  const request=await require('playwright').request.newContext();
  try{
    const base='http://127.0.0.1:'+server.address().port+'/';
    for(const [scenario,expected] of Object.entries({
      ok:['ok','ok','ok'],summary:['ok','ok','http_error'],
      empty:Array(3).fill('invalid_shape'),swapped:Array(3).fill('invalid_shape'),
      version:['invalid_shape','ok','ok'],metrics:['invalid_shape','ok','ok'],
      calendar:['invalid_shape','ok','ok'],reversed:['ok','ok','invalid_shape'],
      duplicate:['ok','invalid_shape','ok'],authority:['ok','invalid_shape','ok'],
      wrongDate:['ok','invalid_shape','ok'],undated:['ok','invalid_shape','ok'],
      laterMismatch:['ok','invalid_shape','ok'],
      missing:['ok','ok','invalid_shape'],
      unicode:['ok','ok','ok'],damaged:['decode_error','decode_error','decode_error'],
      mixed:['http_error','invalid_json','invalid_shape'],
      redirect:['ok','http_error','ok'],disconnect:['request_error','ok','ok']
    })){
      mode=scenario;
      counts.length=0;
      const lines=[];
      const task=observe(request,base,line=>lines.push(line));
      if(mode==='ok')assert.equal((await task).length,3);
      else if(mode==='unicode')assert.deepEqual((await task).map(r=>r.data.target?.name??r.data.sessions[0].target),Array(3).fill('Manciano \u00b0 \ufffd'));
      else await assert.rejects(task,/Feed observations failed/);
      assert(!lines.join('').includes('private'));
      const rows=lines.map(line=>JSON.parse(line.slice('BKL050_JSON_GET '.length)));
      assert.deepEqual(rows.map(r=>r.outcome),expected);
      assert.deepEqual(counts,['/data/realtime/latest-observation.json','/data/scientific-session-catalog.json','/data/home-session-summary.json']);
      assert.deepEqual(counts,rows.map(r=>'/'+r.path));
      assert(rows.every(r=>Number.isFinite(Date.parse(r.utc)) && r.elapsed_ms>=0));
      if(mode==='damaged')assert(rows.every(r=>r.status===200 && r.diagnostics));
      if(mode==='summary')assert.deepEqual(rows[2].diagnostics,
        {cache:'MISS',age_s:0,retry_after_s:120,via_present:true,request_id_present:true});
      if(mode==='mixed')assert.deepEqual(rows[0].diagnostics,
        {cache:'other',age_s:null,retry_after_s:null,via_present:false,request_id_present:false});
      if(mode==='disconnect')assert(!('diagnostics' in rows[0]));
      if(mode==='summary')assert.equal(rows[2].status,503);
      if(mode==='disconnect')assert.equal(rows[0].status,null);
      if(mode==='redirect')assert.equal(rows[1].status,302);
      console.log(mode,JSON.stringify(rows.map(r=>[r.status,r.outcome])));
    }
    for(const [scenario,outcome] of Object.entries({ok:'ok',omitted:'projection_mismatch',
      duplicateReceipt:'projection_mismatch',stale:'projection_mismatch',extra:'projection_mismatch',
      offline:'http_error',corrupt:'decode_error',redirectReceipt:'http_error',summary:'ok',laterMismatch:'ok'})){
      mode=scenario;
      const log=[];
      const task=observe(request,base,line=>log.push(line),receipts);
      if(scenario==='ok')assert.deepEqual((await task)[3].data,receipts);
      else await assert.rejects(task,/Feed observations failed/);
      assert(!log.join('').includes('private'));
      const rows=log.map(line=>JSON.parse(line.slice('BKL050_JSON_GET '.length)));
      assert.equal(rows.length,4);
      assert(rows.every(row=>row.series==='with_transfer_v1'));
      assert.equal(rows[1].outcome,scenario==='laterMismatch'?'invalid_shape':'ok');
      assert.equal(rows[3].outcome,outcome,scenario);
      assert.equal(rows[2].outcome,scenario==='summary'?'http_error':'ok');
    }
    console.log('PASS ten transfer scenarios');
    for (const position of [2,4]) for (const mode of ['ok','request_error','http_error','read_error','decode_error','hash_mismatch']) {
      const trace = [], urls = [];
      const mock = {get:async (url,options)=>{
        urls.push(url);
        assert.equal(options.maxRedirects,0);
        const fault = urls.length === position ? mode : 'ok';
        if (fault==='request_error') throw Error('private');
        return {status:()=>fault==='http_error'?503:200, headers:()=>({'x-cache':'MISS','cookie':'private'}),
          body:async()=>{
            if (fault==='read_error') throw Error('private');
            return fault==='decode_error'?Buffer.from([255]):Buffer.from(fault==='hash_mismatch'?'private':'a\r\n');
          }};
      }};
      const task = observe.scripts(mock,base,()=> 'a\n',line=>trace.push(line));
      if (mode==='ok') await task;
      else await assert.rejects(task,/Script observations failed/);
      const samples=trace.filter(x=>x.startsWith('BKL050_SCRIPT_GET ')).map(x=>JSON.parse(x.slice(18)));
      assert.equal(samples.length,4);
      assert(samples.every(x=>x.series==='with_core_v1'));
      assert.equal(samples[3].path,'javascripts/dsg-enterprise-core.js');
      assert.deepEqual(samples.map(x=>x.outcome),samples.map((_,i)=>i+1===position?mode:'ok'));
      assert.deepEqual(urls,samples.map(x=>base+x.path));
      assert(!trace.join('').includes('private'));
    }
    console.log('PASS twelve script scenarios');
    const lines=[];
    const broken={get:async()=>({status:()=>200,headers:()=>({}),body:async()=>{throw Error('private');}})};
    await assert.rejects(observe(broken,base,line=>lines.push(line)),/Feed observations failed/);
    assert.equal(lines.length,3);
    assert(lines.every(line=>!line.includes('private') && JSON.parse(line.slice('BKL050_JSON_GET '.length)).outcome==='read_error'));
  }finally{await request.dispose();server.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});
