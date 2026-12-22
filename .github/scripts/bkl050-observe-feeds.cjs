'use strict';
const feeds=['data/realtime/latest-observation.json','data/scientific-session-catalog.json','data/home-session-summary.json'];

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
module.exports=async function observe(request,base,emit=line=>console.log(line)){
  const results=[],failures=[];
  for(const path of feeds){
    const row={path,utc:new Date().toISOString(),status:null,outcome:'request_error'};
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
        if(!data || typeof data!=='object' || Array.isArray(data))row.outcome='invalid_shape';
        else{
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
