'use strict';
const fs = require('node:fs');
const crypto = require('node:crypto');
const path = require('node:path');
const vm = require('node:vm');
const assert = require('node:assert/strict');

const prior = 'O:/BKL046-API-probe-R4-Catena-Figli-Reali-20261207';
const digest = value => crypto.createHash('sha256').update(value).digest('hex');
const bytes = fs.readFileSync(path.join(prior,'collauda.cjs'));
const receipt = fs.readFileSync(path.join(prior,'riscontro.json'));
assert.equal(digest(bytes),'e5d51f4f6086d9c37ed64c10658ee8080fc5ac3c48a337608d9f1ce707378a0d');
assert.equal(digest(receipt),'be7e700cea4e5279aa3f87c1f7dac4b457e01acc15ab599d789c7c17d6596586');

function replaceOnce(source,original,newText) {
  assert.equal(source.split(original).length,2,'Unexpected pinned fixture interface');
  return source.replace(original,()=>newText);
}

async function releaseTests() {
  const cases=[];
  for(const [kind,error,active,receipts,commands] of [
    ['terminalRejected',/ORIGINAL_FORMAL_PARENT_COMPLETION/,1,0,0],
    ['activeChanged',/OWN_ACTIVE_CHANGED/,2,0,0],
    ['negativeReleaseAck',/LEASE_NOT_RELEASED/,2,0,1],
    ['guardExitAfterAck',/ORIGINAL_GUARDIAN_CLOSE_UNCONFIRMED|UNEXPECTED_GUARDIAN_EXIT/,2,0,1],
    ['receiptMismatch',/ACTUAL_NORMAL_RELEASE_RECEIPT/,2,1,1],
    ['releaseReplay',/RELEASE_CONSUMED/,2,1,1]
  ]) {
    const f=fixture(kind);
    let releaseResult=null,firstError;
    try {
      await bounded(f.start());
      const {ownership}=f;
      const parent=ownership.parent.child;
      const transport={child:parent,streams:[parent.stdin,parent.stdout,parent.stderr],pending:null,failed:false,closed:null,
        custody(){assert.equal(this.child,parent);},
        lastResponse:{protocol:'DSG_CAL_API_PARENT_RESPONSE_V1',scope:{operationRef:OP},command:'exit',
          parentExit0Eligible:kind!=='terminalRejected',scientificAcceptance:false,
          result:{state:'COMPLETED_FILES_RELEASED',normalParentZeroEligible:true}}};
      ownership.attachTransport(transport);
      parent.stdin.end();
      transport.closed=await bounded(ownership.parent.closePromise);
      assert.deepEqual(transport.closed,{code:0,signal:null});
      if(kind==='releaseReplay') {
        releaseResult=await bounded(ownership.release());
        assert.equal(releaseResult.status,'LEASE_RELEASED');
        assert.equal(JSON.parse(ownership.releaseRaw).reservation,TOKEN);
      }
      await assert.rejects(bounded(ownership.release()),error);
      firstError=ownership.firstError;
      assert(firstError instanceof Error);
      assert.equal(f.activeReads,active);
      assert.equal(f.receiptReads,receipts);
      assert.equal(ownership.releaseRaw!==null,kind==='releaseReplay');
    } finally { await cleanup(f); }
    assert.equal(f.ownership.firstError,firstError);
    const guardian=f.children.find(row=>row.role==='guardian');
    const observed=guardian.errors.join('').split('TEST_RELEASE_OBSERVED\n').length-1;
    assert.equal(observed,commands);
    cases.push({kind,memoryActiveReads:active,memoryReceiptReads:receipts,
      releaseCommandsObserved:observed,firstErrorPreserved:true,
      firstReleaseVerified:releaseResult!==null,repeatOrFailureRejected:true});
  }
  return cases;
}

let code=bytes.toString('utf8');
const releaseLine='    "  }else if(m.command===\'RELEASE\'){send({status:\'LEASE_RELEASED\'});}",';
const guarded=[
  '    "  }else if(m.command===\'RELEASE\'){",',
  '    "    process.stderr.write(\'TEST_RELEASE_OBSERVED\\\\n\');",',
  '    "    send({status:mode===\'negativeReleaseAck\'?\'LEASE_REFUSED\':\'LEASE_RELEASED\'});",',
  '    "    if(mode===\'guardExitAfterAck\')process.exitCode=37;",',
  '    "  }",'
].join('\n');
code=replaceOnce(code,releaseLine,guarded);
code=replaceOnce(code,"return Buffer.from(JSON.stringify({protocol:'DSG_PI_SERIAL_V1',milestone:'BKL-051',operation:OP,reservation:TOKEN}));",
  "return Buffer.from(JSON.stringify({protocol:'DSG_PI_SERIAL_V1',milestone:'BKL-051',operation:kind==='activeChanged'&&activeReads>1?'2'.repeat(32):OP,reservation:TOKEN}));");
code=replaceOnce(code,"return Buffer.from(JSON.stringify({reservation:TOKEN,milestone:'BKL-051',operation:OP,parentExitCode:0}));",
  "return Buffer.from(JSON.stringify({reservation:TOKEN,milestone:'BKL-051',operation:kind==='receiptMismatch'?'2'.repeat(32):OP,parentExitCode:0}));");
const finish="  console.log(JSON.stringify({schema:'BKL046_API_PROBE_REAL_CHILD_SEQUENCE_V1',";
code=replaceOnce(code,finish,
  "  const releaseCases=await ("+releaseTests.toString()+")();\n"+finish);
code=replaceOnce(code,"    finding:'ARB-APIOP-R4-001',descriptorsVerified:2,cases,",
  "    finding:'ARB-APIOP-R4-001',descriptorsVerified:2,cases,releaseCases,");

code=replaceOnce(code,'(function(require,__dirname){', '(function(require,__dirname,fixtureConsole){const console=fixtureConsole;');
code=replaceOnce(code,'})(require,__dirname);','})(require,__dirname,console);');
const checkedConsole={log(text) {
  const current=JSON.parse(text);
  const extended=current.releaseCases;
  delete current.releaseCases;
  assert.deepEqual(current,JSON.parse(receipt.toString('utf8')));
  console.log(JSON.stringify({schema:'BKL046_API_PROBE_R4_UNCERTAIN_RELEASE_V1',
    baselineReproduced:true,baselineCaseCount:current.cases.length,releaseCases:extended,
    authoritativeRegistryAccesses:0,admissionRequested:false,pixInsightStarted:false},null,2));
},error:console.error};
const wrapper='(function(require,__dirname,fixtureConsole){const console=fixtureConsole;\n'+code+'\n})';
vm.runInThisContext(wrapper,{filename:path.join(__dirname,'release-fixture.cjs')})(require,__dirname,checkedConsole);
