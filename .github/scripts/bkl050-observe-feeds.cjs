'use strict';
const feeds=['data/realtime/latest-observation.json','data/scientific-session-catalog.json','data/home-session-summary.json'];

const transfer='data/session-package-transfer.json';
const {isDeepStrictEqual}=require('node:util');

const record=value=>value!==null && typeof value==='object' && !Array.isArray(value);

// Same calendar and ordering rules as DSG.validSessionId in dsg-enterprise-core.js.
function sessionId(value){
  if(typeof value!=='string' || value.length!==21 || !/^\d{4}-\d\d-\d\d_\d{4}-\d\d-\d\d$/.test(value))return false;
  const [start,end]=value.split('_');
  return start<=end && [start,end].every(day=>{
    const date=new Date(day+'T00:00:00Z');
    return !day.startsWith('0000-') && Number.isFinite(date.getTime()) && date.toISOString().slice(0,10)===day;
  });
}

// Individual feed identity only. Publication equality and rendered values are checked separately.
function validFeed(path,data){
  if(!record(data))return false;
  if(path===feeds[0])return data.schema_version==='1.2' && sessionId(data.session_id) && record(data.metrics);
  if(path===feeds[1] && (data.schemaVersion!=='1.5' || data.catalogStatus!=='VERSIONED_ANALYTICS_PROJECTION'))return false;
  if(path===feeds[2] && Object.keys(data).length!==1)return false;
  if(!Array.isArray(data.sessions) || !data.sessions.length)return false;
  const seen=new Set();
  for(const entry of data.sessions){
    if(!record(entry) || !sessionId(entry.sessionId) || seen.has(entry.sessionId))return false;
    // Match scientific-data-engine.js. The reduced home summary omits observationDate.
    if(path===feeds[1] && entry.observationDate!==entry.sessionId.slice(0,10))return false;
    seen.add(entry.sessionId);
  }
  return true;
}

function diagnostics(headers){
  const seconds=name=>{
    const value=(headers[name]||'').trim();
    return /^[0-9]{1,9}$/.test(value)?Number(value):null;
  };
  const cache=(headers['x-cache']||'').trim().toUpperCase();
  return {cache:['HIT','MISS'].includes(cache)?cache:cache?'other':null,
    age_s:seconds('age'),retry_after_s:seconds('retry-after'),
    request_id_present:Boolean(headers['x-github-request-id']),via_present:Boolean(headers.via)};
}

// Record each outcome before enforcing the gate. Never log response bodies or credentials.
module.exports=async function observe(request,base,emit=line=>console.log(line),expectedTransfer){
  const results=[],failures=[];
  for(const path of expectedTransfer ? [...feeds,transfer] : feeds){
    const row={path,utc:new Date().toISOString(),status:null,outcome:'request_error'};
    if(expectedTransfer)row.series='with_transfer_v1';
    const start=performance.now();
    try{
      const response=await request.get(base+path,{maxRedirects:0});
      row.status=response.status();
      row.diagnostics=diagnostics(response.headers());
      if(row.status!==200)row.outcome='http_error';
      else{
        row.outcome='read_error';
        const bytes=await response.body();
        // Reject damaged UTF-8 before JSON parsing can accept replacement characters.
        row.outcome='decode_error';
        const text=new TextDecoder('utf-8',{fatal:true,ignoreBOM:true}).decode(bytes);
        row.outcome='invalid_json';
        const data=JSON.parse(text);
        row.outcome='invalid_shape';
        if(path===transfer){
          row.outcome='projection_mismatch';
          if(isDeepStrictEqual(data,expectedTransfer)){
            results.push({data,response});
            row.outcome='ok';
          }
        }else if(validFeed(path,data)){
          results.push({data,response});
          row.outcome='ok';
        }
      }
    }catch{
      // Keep the stage and status. Provider errors can contain private details.
    }
    row.elapsed_ms=Math.round(performance.now()-start);
    emit('BKL050_JSON_GET '+JSON.stringify(row));
    if(row.outcome!=='ok')failures.push(path+' '+row.outcome+' '+(row.status??'no_status'));
  }
  if(failures.length)throw Error('Feed observations failed: '+failures.join(', '));
  return results;
};

// Script identity is separate from the JSON observations. Never retry a failed GET.
module.exports.scripts = async function scripts(request, base, expected, emit = console.log) {
  const failures = [];
  const hash = value => require('node:crypto').createHash('sha256').update(value.replace(/\r\n/g, '\n')).digest('hex');
  for (const path of ['javascripts/homepage-effects.js', 'javascripts/latest-observation.js', 'javascripts/observatory-status.js',
                      'javascripts/dsg-enterprise-core.js']) {
    const reference = hash(expected(path));
    const row = {path, series:'with_core_v1', utc:new Date().toISOString(), status:null, outcome:'request_error'};
    const start = performance.now();
    let digest;
    try {
      const response = await request.get(base+path, {maxRedirects:0});
      row.status = response.status();
      row.diagnostics = diagnostics(response.headers());
      if (row.status !== 200) row.outcome = 'http_error';
      else {
        row.outcome = 'read_error';
        const bytes = await response.body();
        row.outcome = 'decode_error';
        digest = hash(new TextDecoder('utf-8', {fatal:true, ignoreBOM:true}).decode(bytes));
        row.outcome = digest === reference ? 'ok' : 'hash_mismatch';
      }
    } catch {
      // Only emit bounded diagnostics, never exception details or response bodies.
    }
    row.elapsed_ms = Math.round(performance.now()-start);
    emit('BKL050_SCRIPT_GET '+JSON.stringify(row));
    if (row.outcome === 'ok') emit(path+' '+digest);
    else failures.push(path+' '+row.outcome);
  }
  if (failures.length) throw Error('Script observations failed: '+failures.join(', '));
};
