'use strict';
const fs = require('node:fs');
const crypto = require('node:crypto');
const path = require('node:path');
const vm = require('node:vm');
const assert = require('node:assert/strict');

const previous = 'O:/BKL046-API-probe-R4-ordine-v540/verifica.cjs';
const digest = value => crypto.createHash('sha256').update(value).digest('hex');
const bytes = fs.readFileSync(previous);
assert.equal(digest(bytes),'bd0715ce2bcef834b5e8dcdde8beafe2078c3c77e69f9fffad9d0b8d4bb5764b');
assert.equal(digest(fs.readFileSync(process.execPath)),
  'b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484');
const boundary = 'const tick = () =>';
const source = bytes.toString('utf8');
assert.equal(source.split(boundary).length,2);
const prefix = source.slice(0,source.indexOf(boundary));

async function suite() {
  const processes = require('node:child_process');
  const pathLib = require('node:path');
  const missing = pathLib.join(__dirname,'missing-child-for-custody-test.exe');
  assert.equal(fs.existsSync(missing),false);
  const partnerCode = [
    "const fs=require('node:fs');",
    "const wrong=process.argv[1]==='wrongPid';",
    "fs.writeSync(3,String(process.pid+(wrong?1:0))+' 123456789\\n');",
    "fs.closeSync(3);",
    "process.stdin.on('end',()=>{if(process.argv[1]==='parentExit37')process.exitCode=37;});",
    "process.stdin.resume();"
  ].join('\n');
  const guardianCode = [
    "const readline=require('node:readline');",
    "const mode=process.argv[1],caller=Number(process.argv[2]);",
    "if(mode==='guardianClosed'){process.exit(37);}",
    "const rl=readline.createInterface({input:process.stdin});",
    "function send(msg){process.stdout.write(JSON.stringify(msg)+'\\n');}",
    "send({status:mode==='refused'?'LEASE_DENIED':'LEASE_READY'});",
    "rl.on('line',line=>{",
    "  const m=JSON.parse(line);",
    "  if(m.command==='BIND_ORIGINAL'){",
    "    send({status:'ORIGINAL_BOUND',pid:m.pid,creationFiletime:mode==='wrongTime'?'123456790':m.creationFiletime,callerPid:caller});",
    "  }else if(m.command==='RELEASE'){send({status:'LEASE_RELEASED'});}",
    "  else{process.exitCode=41;rl.close();}",
    "});"
  ].join('\n');

  async function bounded(promise) {
    let timeout;
    try {
      return await Promise.race([promise,new Promise((_,reject)=>{
        timeout=setTimeout(()=>reject(Error('Fixture wait timed out')),12000);
      })]);
    } finally { clearTimeout(timeout); }
  }

  function fixture(kind) {
    const children=[];
    const timeline=[];
    let activeReads=0,receiptReads=0,parentStarts=0;
    const spawn=(role,code,args,fail=false)=>{
      const child=processes.spawn(fail?missing:process.execPath,fail?[]:['-e',code,...args],
        {windowsHide:true,stdio:role==='parent'?['pipe','pipe','pipe','pipe']:['pipe','pipe','pipe']});
      const errors=[];
      child.stderr.on('data',data=>errors.push(data.toString()));
      const completed=new Promise(resolve=>child.once('close',(code,signal)=>resolve({code,signal})));
      children.push({role,child,completed,errors});
      return child;
    };
    const host={crypto,fs:{readFileSync(file){
      if (file===registry+'/state/active.json') {
        activeReads++;
        timeline.push('active-read-memory');
        return Buffer.from(JSON.stringify({protocol:'DSG_PI_SERIAL_V1',milestone:'BKL-051',operation:OP,reservation:TOKEN}));
      }
      if (file===registry+'/state/'+TOKEN+'-released.json') {
        receiptReads++;
        timeline.push('receipt-read-memory');
        return Buffer.from(JSON.stringify({reservation:TOKEN,milestone:'BKL-051',operation:OP,parentExitCode:0}));
      }
      assert(staticBytes.has(file),'Non-fixture filesystem read refused');
      return staticBytes.get(file);
    }},cp:{spawn(_exe,args){
      assert(args.includes('--guardian')&&args.includes('--identity-v2'));
      timeline.push('start-guardian-test-witness');
      return spawn('guardian',guardianCode,[kind,String(process.pid)],kind==='missingGuardian');
    }},require(name){
      assert(['node:path','node:vm'].includes(name));
      return localRequire(name);
    }};
    const ownership=new OwnedCommonAdmission(host,OP);
    return {ownership,children,timeline,get parentStarts(){return parentStarts;},
      get activeReads(){return activeReads;},get receiptReads(){return receiptReads;},
      start(){return ownership.start(protocol,()=>{
        parentStarts++;
        timeline.push('start-parent-test-witness');
        return spawn('parent',partnerCode,[kind],kind==='missingParent');
      },child=>{
        assert.equal(child,children.find(p=>p.role==='parent').child);
        timeline.push('original-retained');
      });}
    };
  }

  async function cleanup(fixture) {
    for(const {child} of fixture.children)
      if(child.exitCode===null&&child.signalCode===null&&!child.stdin.destroyed) child.stdin.end();
    try { await bounded(Promise.all(fixture.children.map(x=>x.completed))); }
    catch(error) {
      for(const {child} of fixture.children)
        if(child.exitCode===null&&child.signalCode===null&&child.pid) child.kill();
      throw error;
    }
  }

  const cases=[];
  for(const [kind,error,parents] of [
    ['missingGuardian',/API_PROBE_COMMON_ORIGINAL_CHILD/,0],
    ['guardianClosed',/GUARDIAN_EXIT/,0],
    ['refused',/LEASE_NOT_READY/,0],
    ['missingParent',/API_PROBE_COMMON_ORIGINAL_CHILD/,1],
    ['wrongPid',/ORIGINAL_IDENTITY_FRAME_INVALID/,1],
    ['wrongTime',/ORIGINAL_BIND_MISMATCH/,1]
  ]) {
    const f=fixture(kind);
    try {
      await assert.rejects(bounded(f.start()),error);
      assert.equal(f.parentStarts,parents);
      assert.equal(f.activeReads,0);
      assert.equal(f.receiptReads,0);
      assert.equal(f.ownership.reservation,null);
      const slot=kind==='missingGuardian'?f.ownership.guardian:kind==='missingParent'?f.ownership.parent:null;
      if(slot){
        await bounded(slot.closePromise);
        assert.equal(slot.error.code,'ENOENT');
        assert.equal(slot.child,f.children.find(child=>child.role===slot.role).child);
        assert.equal(f.ownership.firstError.message,'API_PROBE_COMMON_ORIGINAL_CHILD');
      }
      cases.push({kind,parentStarts:parents,memoryActiveReads:0,memoryReceiptReads:0,
                  capturedMissingChild:slot!==null,blocked:true});
    } finally { await cleanup(f); }
  }

  for (const kind of ['parentExit37','guardianLostAfterBind']) {
    const f=fixture(kind);
    try {
      await bounded(f.start());
      const {ownership}=f;
      const parent=ownership.parent.child;
      const transport={child:parent,streams:[parent.stdin,parent.stdout,parent.stderr],pending:null,failed:false,closed:null,
        custody(){assert.equal(this.child,parent);},
        lastResponse:{protocol:'DSG_CAL_API_PARENT_RESPONSE_V1',scope:{operationRef:OP},command:'exit',
          parentExit0Eligible:true,scientificAcceptance:false,result:{state:'COMPLETED_FILES_RELEASED',normalParentZeroEligible:true}}};
      ownership.attachTransport(transport);
      if(kind==='guardianLostAfterBind'){
        ownership.guardian.child.stdin.end();
        assert.deepEqual(await bounded(ownership.guardian.closePromise),{code:0,signal:null});
      }
      parent.stdin.end();
      transport.closed=await bounded(ownership.parent.closePromise);
      assert.equal(transport.closed.code,kind==='parentExit37'?37:0);
      await assert.rejects(bounded(ownership.release()),
        kind==='parentExit37'?/ORIGINAL_COMPLETED_TRANSPORT/:/UNEXPECTED_GUARDIAN_EXIT/);
      assert.equal(f.activeReads,1);
      assert.equal(f.receiptReads,0);
      assert.equal(ownership.guardianReleaseStarted,false);
      cases.push({kind,parentStarts:1,memoryActiveReads:1,memoryReceiptReads:0,releaseRefused:true});
    } finally { await cleanup(f); }
  }

  const f=fixture('positive');
  try {
    const reservation=await bounded(f.start());
    const {ownership}=f;
    const parent=ownership.parent.child;
    assert.equal(reservation.child,parent);
    assert.deepEqual(f.timeline,['start-guardian-test-witness','start-parent-test-witness','original-retained','active-read-memory']);
    const transport={child:parent,streams:[parent.stdin,parent.stdout,parent.stderr],pending:null,failed:false,closed:null,
      custody(){assert.equal(this.child,parent);},
      lastResponse:{protocol:'DSG_CAL_API_PARENT_RESPONSE_V1',scope:{operationRef:OP},command:'exit',
        parentExit0Eligible:true,scientificAcceptance:false,result:{state:'COMPLETED_FILES_RELEASED',normalParentZeroEligible:true}}};
    ownership.attachTransport(transport);
    parent.stdin.end();
    transport.closed=await bounded(ownership.parent.closePromise);
    assert.deepEqual(transport.closed,{code:0,signal:null});
    assert.equal((await bounded(ownership.release())).status,'LEASE_RELEASED');
    assert.equal(ownership.failed,false);
    assert.equal(f.activeReads,2);
    assert.equal(f.receiptReads,1);
    assert.equal(JSON.parse(ownership.releaseRaw).reservation,TOKEN);
    cases.push({kind:'positive',parentStarts:1,memoryActiveReads:2,memoryReceiptReads:1,
      originalParentRetained:true,guardianCleanClose:true,simulatedRelease:true});
  } finally { await cleanup(f); }

  console.log(JSON.stringify({schema:'BKL046_API_PROBE_REAL_CHILD_SEQUENCE_V1',
    finding:'ARB-APIOP-R4-001',descriptorsVerified:2,cases,
    actualNodeChildren:true,identityCreationTimeFixture:true,coordinatorStateSimulated:true,
    authoritativeRegistryAccesses:0,admissionRequested:false,pixInsightStarted:false},null,2));
}

const moduleDriver = '(function(require,__dirname){'+prefix+'\n('+suite.toString()+')().catch(error=>{console.error(error);process.exitCode=1;});\n})';
vm.runInThisContext(moduleDriver,{filename:path.join(__dirname,'fixture-driver.cjs')})(require,__dirname);
