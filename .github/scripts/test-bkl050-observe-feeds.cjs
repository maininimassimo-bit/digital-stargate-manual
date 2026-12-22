'use strict';
const assert=require('node:assert/strict');
const http=require('node:http');
const observe=require('./bkl050-observe-feeds.cjs');

(async()=>{
  const counts=[];
  let mode='ok';
  const server=http.createServer((req,res)=>{
    counts.push(req.url);
    const target=req.url.endsWith('home-session-summary.json')?'summary':req.url.includes('catalog')?'catalog':'latest';
    const sessionId='2024-02-29_2024-03-01';
    const targetName=mode==='unicode'?'Manciano \u00b0 \ufffd':'private';
    const session={sessionId,target:targetName};
    const latest={schema_version:'1.2',session_id:sessionId,metrics:{},target:{name:targetName}};
    const catalog={schemaVersion:'1.5',catalogStatus:'VERSIONED_ANALYTICS_PROJECTION',sessions:[session]};
    const summary={sessions:[session]};
    if(mode==='empty')return res.end('{}');
    if(mode==='swapped')return res.end(JSON.stringify({latest:summary,catalog:latest,summary:catalog}[target]));
    if(mode==='duplicate')catalog.sessions.push(session);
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
    const lines=[];
    const broken={get:async()=>({status:()=>200,headers:()=>({}),body:async()=>{throw Error('private');}})};
    await assert.rejects(observe(broken,base,line=>lines.push(line)),/Feed observations failed/);
    assert.equal(lines.length,3);
    assert(lines.every(line=>!line.includes('private') && JSON.parse(line.slice('BKL050_JSON_GET '.length)).outcome==='read_error'));
  }finally{await request.dispose();server.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});
