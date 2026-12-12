
'use strict';
const fs=require('node:fs');
const {spawn}=require('node:child_process');
const assert=require('node:assert/strict');
const {waitForTicket}=require('./startup_ticket.cjs');
const {consume}=require('./ticket.cjs');
const [mode,encoded]=process.argv.slice(2);
const policy=JSON.parse(Buffer.from(encoded,'base64'));
if(mode==='witness'){
  const bridge=spawn(process.execPath,[__filename,'bridge',encoded],{stdio:['ignore','inherit','inherit'],windowsHide:true});
  bridge.on('error',error=>{console.error(error);process.exitCode=1;});
  bridge.on('exit',code=>{process.exitCode=code===0?0:1;});
}else if(mode==='bridge'){
  (async()=>{
    assert(!fs.existsSync(policy.ticketFile));
    console.log(JSON.stringify({status:'BRIDGE_WAITING',parentPid:process.ppid}));
    try{
      await waitForTicket(policy.ticketFile,{waitMs:policy.waitMs,intervalMs:30});
    }catch(error){
      if(!policy.expectTimeout||error.message!=='IGAPS_STARTUP_TICKET_TIMEOUT') throw error;
      console.log(JSON.stringify({status:'BRIDGE_TIMEOUT_NO_TICKET'}));
      return;
    }
    assert(!policy.expectTimeout);
    const launch=consume(policy);
    console.log(JSON.stringify({status:'BRIDGE_CONSUMED',witnessPid:launch.config.binding.nativePeer.pid}));
  })().catch(error=>{console.error(error);process.exitCode=1;});
}

