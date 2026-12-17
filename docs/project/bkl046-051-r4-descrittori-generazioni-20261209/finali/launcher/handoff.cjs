'use strict';

const consumed=new WeakSet();

function sendAuthorityToOriginal(owned, grant, handoff) {
   const child=owned?.child;
   const pipe=child?.stdio?.[4];
   if(!pipe||!pipe.writable||child.stdio.slice(0,4).includes(pipe)||
      owned.identity?.status!=='ORIGINAL_BOUND'||owned.identity.pid!==child.pid||
      owned.identity.callerPid!==process.pid||
      child.exitCode!==null||child.signalCode!==null||
      consumed.has(child))
      throw Error('F06_HANDOFF_NOT_ORIGINAL');
   if (!grant || grant.operation!=='05664aa9514d4debb235d72284e00693'||
       !/^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/.test(grant.reservation)||
       !Number.isSafeInteger(grant.guardianPid)||grant.guardianPid<=0||grant.guardianPid===child.pid||
       ![grant.activeSha256,grant.originalSha256].every(value=>/^[0-9a-f]{64}$/.test(value)))
      throw Error('F06_HANDOFF_GRANT_SCOPE');
   const body={protocol:'DSG_BKL051_F06_PARENT_AUTHORITY_HANDOFF_V1',
      reservation:grant.reservation,guardianPid:grant.guardianPid,
      activeSha256:grant.activeSha256,originalSha256:grant.originalSha256};
   for(const name of ['trust','arb','rq','owner','verifier']){
      const raw=handoff[name];
      if(!Buffer.isBuffer(raw)||raw.length===0||raw.length>65536)throw Error('F06_HANDOFF_BYTES:'+name);
      body[name]=raw.toString('base64');
   }
   const frame=JSON.stringify(body)+'\n';
   if(Buffer.byteLength(frame)>384*1024)throw Error('F06_HANDOFF_FRAME');
   consumed.add(child);
   return new Promise((resolve,reject)=>{
      const deadline=process.hrtime.bigint()+15000000000n;
      let settled=false;
      const error=()=>Error('F06_HANDOFF_TIMEOUT');
      const timer=setTimeout(()=>finish(error()),15000);
      const childClosed=()=>finish(Error('F06_HANDOFF_PARENT_EXITED'));
      const pipeClosed=()=>finish(Error('F06_HANDOFF_PIPE_CLOSED'));
      function finish(failure){
         if(settled)return;
         settled=true;
         clearTimeout(timer);
         child.removeListener('exit',childClosed);
         child.removeListener('close',childClosed);
         pipe.removeListener('close',pipeClosed);
         pipe.removeListener('error',finish);
         if(failure){
            pipe.once('error',()=>{});
            pipe.destroy();
            reject(failure);
         }else resolve();
      }
      child.once('exit',childClosed);
      child.once('close',childClosed);
      pipe.once('close',pipeClosed);
      pipe.once('error',finish);
      try {
         pipe.end(frame,writeError=>{
            if(writeError)finish(writeError);
            else if(process.hrtime.bigint()>=deadline)finish(error());
            else if(child.exitCode!==null||child.signalCode!==null)childClosed();
            else finish();
         });
      } catch(failure){finish(failure);}
   });
}
module.exports={sendAuthorityToOriginal};
