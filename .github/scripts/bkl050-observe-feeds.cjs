'use strict';
const feeds=['data/realtime/latest-observation.json','data/scientific-session-catalog.json','data/home-session-summary.json'];

// Record each outcome before enforcing the gate. Never log response bodies or credentials.
module.exports=async function observe(request,base,emit=line=>console.log(line)){
  const results=[],failures=[];
  for(const path of feeds){
    const row={path,utc:new Date().toISOString(),status:null,outcome:'request_error'};
    const start=performance.now();
    try{
      const response=await request.get(base+path,{maxRedirects:0});
      row.status=response.status();
      if(row.status!==200)row.outcome='http_error';
      else{
        row.outcome='invalid_json';
        const data=await response.json();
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
