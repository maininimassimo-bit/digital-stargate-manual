'use strict';

const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const sha=raw=>crypto.createHash('sha256').update(raw).digest('hex');
const hex=/^[a-f0-9]{64}$/;
const mark='DSG_BKL046_G191B2B_TERMINAL_V1 ';
const operation='BKL046_G191B2B_9661_DSG_SHARED_001';
const inputPin='5206a2839be5afc607b29aba869646f9334db583a6952afa16c955048d7c4e19';
const expectedCases=[{"mode":"circleIncludesRecordedDQ256","skyPixels":[35,48],"shortRate":669461.5081708997,"longRate":661907.0286458334,"ratioMinusOne":-0.011284412072781635,"calspecRelativeDifference":{"g191b2b_mod_012.fits":-0.01360853980306087,"g191b2b_stiswfcnic_004.fits":-0.013169083072961385}},{"mode":"excludeOnlyLongDQ256","skyPixels":[35,48],"shortRate":669461.5081708997,"longRate":283649.2109375,"ratioMinusOne":-0.5763024349040091,"calspecRelativeDifference":{"g191b2b_mod_012.fits":-0.577298401056779,"g191b2b_stiswfcnic_004.fits":-0.5771100792089374}},{"mode":"circleIncludesRecordedDQ256","skyPixels":[42,55],"shortRate":669500.0861390037,"longRate":662716.9036458334,"ratioMinusOne":-0.01013171265188162,"calspecRelativeDifference":{"g191b2b_mod_012.fits":-0.012401642536142177,"g191b2b_stiswfcnic_004.fits":-0.0119616481096535}},{"mode":"excludeOnlyLongDQ256","skyPixels":[42,55],"shortRate":669500.0861390037,"longRate":284450.0442708333,"ratioMinusOne":-0.5751306830873583,"calspecRelativeDifference":{"g191b2b_mod_012.fits":-0.5761049779220266,"g191b2b_stiswfcnic_004.fits":-0.575916124380786}}];
const reflected=['operation','requestId','reservation','subjectSha256','admissionBindingSha256',
                 'inputManifestSha256','pixInsightSha256','process'];
const id=['pid','creationFiletime','sessionId','windowId'];
const utf8=new TextDecoder('utf-8',{fatal:true});

function digest(raw,max) {
  assert(Buffer.isBuffer(raw)&&raw.length>0&&raw.length<=max,'SATURATION_EXIT_BYTE_RANGE');
  return sha(raw);
}


// freeze_outputs.py writes exactly these three uncompressed, deterministic ZIP members.
const {crc32}=require('node:zlib');
const zipMembers=[['binding.json',4096],['numerical-seal.json',4096],['numerical/uscite.json',1048576]];
const bindingFields=['requestId','reservation','subjectSha256','admissionBindingSha256','inputManifestSha256'];
const localTemplate=Buffer.alloc(30);
localTemplate.writeUInt32LE(0x04034b50,0);
localTemplate.writeUInt16LE(20,4);
localTemplate.writeUInt16LE(33,12);
const centralTemplate=Buffer.alloc(46);
centralTemplate.writeUInt32LE(0x02014b50,0);
centralTemplate.writeUInt16LE(20,4);
centralTemplate.writeUInt16LE(20,6);
centralTemplate.writeUInt16LE(33,14);
centralTemplate.writeUInt32LE(0x01800000,38);
const endTemplate=Buffer.alloc(22);
endTemplate.writeUInt32LE(0x06054b50,0);
endTemplate.writeUInt16LE(zipMembers.length,8);
endTemplate.writeUInt16LE(zipMembers.length,10);

function archiveMembers(archive) {
  digest(archive,1048576+2*4096+512);
  const items=new Map();
  const central=[];
  let offset=0;
  for (const [member,limit] of zipMembers) {
    const name=Buffer.from(member,'ascii');
    const start=offset+localTemplate.length+name.length;
    assert(start<=archive.length,'SATURATION_EXIT_ARCHIVE_HEADER');
    const size=archive.readUInt32LE(offset+18);
    assert(size>0&&size<=limit&&start+size<=archive.length,'SATURATION_EXIT_ARCHIVE_MEMBER_SIZE');
    const data=archive.subarray(start,start+size);
    const crc=crc32(data);
    const local=Buffer.from(localTemplate);
    local.writeUInt32LE(crc,14);
    local.writeUInt32LE(size,18);
    local.writeUInt32LE(size,22);
    local.writeUInt16LE(name.length,26);
    assert(archive.subarray(offset,start).equals(Buffer.concat([local,name])),'SATURATION_EXIT_ARCHIVE_MEMBER');
    const directory=Buffer.from(centralTemplate);
    directory.writeUInt32LE(crc,16);
    directory.writeUInt32LE(size,20);
    directory.writeUInt32LE(size,24);
    directory.writeUInt16LE(name.length,28);
    directory.writeUInt32LE(offset,42);
    central.push(directory,name);
    items.set(member,data);
    offset=start+size;
  }
  const directory=Buffer.concat(central);
  const trailer=Buffer.from(endTemplate);
  trailer.writeUInt32LE(directory.length,12);
  trailer.writeUInt32LE(offset,16);
  assert(archive.subarray(offset).equals(Buffer.concat([directory,trailer])),'SATURATION_EXIT_ARCHIVE_DIRECTORY');
  return items;
}

function checkArchive(archive,context) {
  const members=archiveMembers(archive);
  const bound=members.get('binding.json');
  const seal=members.get('numerical-seal.json');
  const inventory=members.get('numerical/uscite.json');
  assert(sha(bound)===context.storageBindingSha256&&sha(seal)===context.sealSha256&&
    sha(inventory)===context.inventorySha256,'SATURATION_EXIT_ARCHIVE_PIN');
  const expected=Object.fromEntries(bindingFields.map(key=>[key,context[key]]));
  expected.pid=context.process.pid;
  expected.creationFiletime=context.process.creationFiletime;
  assert.deepEqual(JSON.parse(utf8.decode(bound)),expected,'SATURATION_EXIT_ARCHIVE_BINDING');
  assert.deepEqual(JSON.parse(utf8.decode(seal)),{
    schema:'BKL046_G191B2B_NUMERICAL_SEAL_V1',bindingSha256:context.storageBindingSha256,
    manifestSha256:context.inventorySha256,cases:4
  },'SATURATION_EXIT_ARCHIVE_SEAL');
  const result=JSON.parse(utf8.decode(inventory));
  assert(context.operation===operation&&context.inputManifestSha256===inputPin&&
    result.schema==='BKL046_G191B2B_PJSR_APERTURE_RESULT_V1'&&result.fixtureSha256===inputPin&&
    Array.isArray(result.cases)&&result.cases.length===4,'G191_EXIT_ARCHIVE_INVENTORY');
  const keys=(got,want)=>got&&typeof got==='object'&&Object.keys(got).length===Object.keys(want).length&&
    Object.keys(want).every(key=>Object.hasOwn(got,key));
  const near=(got,want)=>Number.isFinite(got)&&Math.abs(got-want)<=1e-10*Math.max(1,Math.abs(want));
  assert.deepEqual(Object.keys(result).sort(),['cases','fixtureSha256','schema'],'G191_EXIT_TOP_FIELDS');
  for (const [i,row] of result.cases.entries()) {
    const want=expectedCases[i];
    assert(keys(row,want)&&row.mode===want.mode,'G191_EXIT_CASE_SCOPE');
    assert.deepEqual(row.skyPixels,want.skyPixels,'G191_EXIT_SKY');
    for (const name of ['shortRate','longRate','ratioMinusOne'])
      assert(near(row[name],want[name]),'G191_EXIT_NUMERIC');
    assert(keys(row.calspecRelativeDifference,want.calspecRelativeDifference),'G191_EXIT_CALSPEC_SET');
    for (const [name,value] of Object.entries(want.calspecRelativeDifference))
      assert(near(row.calspecRelativeDifference[name],value),'G191_EXIT_CALSPEC');
  }
  return sha(archive);
}

function terminal({context,consoleBytes,frameBytes,sealBytes,observed}) {
  const captureSha256=digest(frameBytes,32*1024*1024);
  const consoleSha256=digest(consoleBytes,1048576);
  const sealSha256=digest(sealBytes,4096);
  assert(sealSha256===context.sealSha256&&captureSha256===observed.captureSha256&&
    consoleSha256===observed.consoleSha256&&id.every(k=>context.process[k]===observed[k])&&
    observed.requestId===context.requestId&&observed.reservation===context.reservation,
    'SATURATION_EXIT_TERMINAL_OBSERVATION');
  const seal=JSON.parse(sealBytes);
  assert(seal.schema==='BKL046_G191B2B_NUMERICAL_SEAL_V1'&&seal.cases===4&&
    seal.bindingSha256===context.storageBindingSha256&&seal.manifestSha256===context.inventorySha256&&
    hex.test(context.inventorySha256),'SATURATION_EXIT_TERMINAL_SEAL');
  const lines=utf8.decode(consoleBytes).split(/\r?\n/).map(line=>line.trim());
  const expected=mark+[context.requestId,context.reservation,context.subjectSha256,
    context.admissionBindingSha256,context.inventorySha256].join(' ');
  assert.deepEqual(lines.filter(line=>line.startsWith(mark)),[expected],'SATURATION_EXIT_EXACT_CONSOLE_MARKER');
  return {captureSha256,consoleSha256,sealSha256};
}

function createExitSigner({context,privateKey,expectedPublic,contextBytes}) {
  assert(crypto.createPublicKey(privateKey).export({type:'spki',format:'der'}).toString('base64')===expectedPublic,
    'SATURATION_EXIT_WRONG_SIGNER');
  assert.deepEqual(JSON.parse(contextBytes),context,'SATURATION_EXIT_CONTEXT_BYTES');
  const snapshot=JSON.parse(contextBytes);
  const contextSha256=digest(contextBytes,8192);
  let approved, issued=false;

  return {
    confirmTerminal(options) {
      assert(!approved&&!issued,'SATURATION_EXIT_TERMINAL_ALREADY_CHECKED');
      approved=terminal({...options,context:snapshot});
      return {...approved};
    },
    issue({exit,registry,archive,sealedUtc,observedUtc,failurePresent}) {
      assert(approved&&!issued,'SATURATION_EXIT_ORDER');
      issued=true;
      assert(failurePresent===false&&exit.requestId===snapshot.requestId&&exit.reservation===snapshot.reservation&&
        id.every(k=>exit[k]===snapshot.process[k])&&exit.sameHandle===true&&exit.normalClose===true&&exit.code===0&&
        exit.captureSha256===approved.captureSha256&&exit.sealSha256===approved.sealSha256,
        'SATURATION_EXIT_OWNED_EXIT');
      assert(registry.originalParentStillOwned===true&&registry.reservationStillHeld===true&&
        registry.activeSha256===snapshot.activeSha256&&registry.originalSha256===snapshot.originalSha256,
        'SATURATION_EXIT_REGISTRY');
      const timeline=[snapshot.startedUtc,sealedUtc,exit.closedUtc,exit.exitedUtc,observedUtc].map(Date.parse);
      assert(timeline.every((v,i)=>Number.isFinite(v)&&(!i||timeline[i-1]<=v)),'SATURATION_EXIT_TIME_ORDER');
      const scope=Object.fromEntries(reflected.map(k=>[k,snapshot[k]]));
      const envelope={schema:'BKL046_G191B2B_POSTEXIT_ENVELOPE_V1',...scope,contextSha256,
        exit:Object.fromEntries([...id,'code','normalClose','sameHandle','closedUtc','exitedUtc'].map(k=>[k,exit[k]])),
        activeSha256:registry.activeSha256,originalSha256:registry.originalSha256,
        originalParentStillOwned:true,reservationStillHeld:true,sealedUtc,observedUtc,
        archiveBytes:archive.length,archiveSha256:checkArchive(archive,snapshot),...approved};
      const raw=Buffer.from(JSON.stringify(envelope));
      assert(raw.length<=8192,'SATURATION_EXIT_ENVELOPE_BYTES');
      return {bodyBase64:raw.toString('base64'),signature:crypto.sign(null,raw,privateKey).toString('base64')};
    }
  };
}

function readSignedExit(packet,peerPublic,expectedContextBytes,archive) {
  const key=crypto.createPublicKey({key:Buffer.from(peerPublic,'base64'),type:'spki',format:'der'});
  assert(key.asymmetricKeyType==='ed25519','SATURATION_EXIT_KEY_TYPE');
  const raw=Buffer.from(packet.bodyBase64,'base64');
  const signature=Buffer.from(packet.signature,'base64');
  assert(raw.toString('base64')===packet.bodyBase64&&raw.length>0&&raw.length<=8192&&
    signature.toString('base64')===packet.signature&&crypto.verify(null,raw,key,signature),'SATURATION_EXIT_SIGNATURE');
  const context=JSON.parse(expectedContextBytes);
  const report=JSON.parse(raw);
  assert(report.schema==='BKL046_G191B2B_POSTEXIT_ENVELOPE_V1'&&
    report.contextSha256===digest(expectedContextBytes,8192),'SATURATION_EXIT_CONTEXT_PIN');
  for (const k of reflected) assert.deepEqual(report[k],context[k],'SATURATION_EXIT_CONTEXT:'+k);
  assert(report.archiveSha256===checkArchive(archive,context)&&report.archiveBytes===archive.length&&report.sealSha256===context.sealSha256,'SATURATION_EXIT_ARCHIVE_RECEIPT');
  return {bytes:raw,sha256:sha(raw)};
}
module.exports={createExitSigner,readSignedExit};

/** A single release attempt, on the guardian stream already owned by the launcher. */
function createReleaseCheck({contextBytes,peerPublic,readHeldRecords,sendRelease,readReleasedRecords}) {
  assert(typeof readHeldRecords==='function'&&typeof sendRelease==='function'&&typeof readReleasedRecords==='function','CAL9560_RELEASE_CHANNEL');
  digest(contextBytes,8192);
  const scope=Buffer.from(contextBytes);
  const context=JSON.parse(utf8.decode(scope));
  let used=false;
  return async function release({packet,archive}) {
    assert(!used,'CAL9560_RELEASE_ALREADY_ATTEMPTED');
    used=true;
    const verified=readSignedExit(packet,peerPublic,scope,archive);
    const envelope=JSON.parse(utf8.decode(verified.bytes));
    assert(envelope.originalParentStillOwned===true&&envelope.reservationStillHeld===true&&
      envelope.activeSha256===context.activeSha256&&envelope.originalSha256===context.originalSha256&&
      envelope.exit.code===0&&envelope.exit.normalClose===true&&envelope.exit.sameHandle===true&&
      id.every(key=>envelope.exit[key]===context.process[key]),'CAL9560_RELEASE_RECEIPT');
    const {active,original,released}=await readHeldRecords();
    assert(released===null,'CAL9560_RELEASE_PRIOR_RECEIPT');
    assert(digest(active,4096)===context.activeSha256&&digest(original,4096)===context.originalSha256,
      'CAL9560_RELEASE_HELD_BYTES');
    const activeRecord=JSON.parse(utf8.decode(active));
    const originalRecord=JSON.parse(utf8.decode(original),(key,value,token)=>{
      if(key!=='creationFiletime') return value;
      assert(typeof value==='number'&&/^[1-9][0-9]{0,18}$/.test(token.source),
        'CAL9560_RELEASE_FILETIME');
      return token.source;
    });
    assert(activeRecord.protocol==='DSG_PI_SERIAL_V1'&&activeRecord.milestone==='BKL-046'&&
      activeRecord.operation===context.operation&&activeRecord.reservation===context.reservation&&
      originalRecord.pid===context.process.pid&&originalRecord.creationFiletime===context.process.creationFiletime,
      'CAL9560_RELEASE_SCOPE');
    const reply=await sendRelease({command:'RELEASE'});
    assert.deepEqual(reply,{status:'LEASE_RELEASED'},'CAL9560_RELEASE_ACK');

    const after=await readReleasedRecords();
    assert(after.active===null&&digest(after.original,4096)===context.originalSha256,
      'CAL9560_RELEASE_READBACK_STATE');
    assert(Buffer.isBuffer(after.released),'CAL9560_RELEASE_READBACK_MISSING');
    const commonReceiptSha256=digest(after.released,4096);
    const {parentExitCode,releasedUTC,...releasedRecord}=JSON.parse(utf8.decode(after.released));
    const releasedAt=Date.parse(releasedUTC);
    assert(parentExitCode===0&&typeof releasedUTC==='string'&&Number.isFinite(releasedAt)&&
      releasedAt>=Date.parse(envelope.exit.exitedUtc),'CAL9560_RELEASE_READBACK_RECEIPT');
    assert.deepEqual(releasedRecord,activeRecord,'CAL9560_RELEASE_READBACK_BINDING');
    return {receiptSha256:verified.sha256,commonReceiptSha256,status:reply.status};
  };
}
module.exports.createReleaseCheck=createReleaseCheck;



const fs=require('node:fs');
const {createInterface}=require('node:readline');
async function run(){
 const input=createInterface({input:process.stdin})[Symbol.asyncIterator]();
 const row=JSON.parse((await input.next()).value);
 const load=name=>Buffer.from(row[name],'base64');
 const context=row.context;
 const contextBytes=Buffer.from(JSON.stringify(context));
 const {privateKey,publicKey}=crypto.generateKeyPairSync('ed25519');
 const peerPublic=publicKey.export({format:'der',type:'spki'}).toString('base64');
 const frameBytes=load('frame');
 const consoleBytes=load('console');
 const observed=row.observation;
 const signer=createExitSigner({context,privateKey,expectedPublic:peerPublic,contextBytes});
 signer.confirmTerminal({frameBytes,consoleBytes,sealBytes:load('seal'),observed});
 const realArchive=load('archive');
 const packet=signer.issue({archive:realArchive,sealedUtc:row.sealedUtc,observedUtc:row.observedUtc,failurePresent:false,
   registry:{activeSha256:context.activeSha256,originalSha256:context.originalSha256,
     originalParentStillOwned:true,reservationStillHeld:true},
   exit:row.exit});
 const readOptional=file=>{
   try { return fs.readFileSync(file); }
   catch(error) {
     if(error.code==='ENOENT') return null;
     throw error;
   }
 };
 const readRecords=()=>({active:readOptional(row.activePath),original:readOptional(row.originalPath),
   released:readOptional(row.releasedPath)});
 const release=createReleaseCheck({contextBytes,peerPublic,
   readHeldRecords:readRecords,readReleasedRecords:()=>{
     const records=readRecords();
     if(row.case==='missing-readback') records.released=null;
     if(row.case==='wrong-readback'){
       const wrong=JSON.parse(records.released);
       wrong.operation='OTHER_OPERATION';
       records.released=Buffer.from(JSON.stringify(wrong));
     }
     return records;
   },
   sendRelease:async command=>{
     console.log(JSON.stringify(command));
     return JSON.parse((await input.next()).value);
   }});
 const archive=Buffer.from(realArchive);
 if(row.case==='altered') archive[50]^=1;
 try {
   const result=await release({packet,archive});
   assert.equal(row.case,'valid');
   console.log(JSON.stringify({...result,packet,peerPublic,contextBase64:contextBytes.toString('base64')}));
 } catch(error) {
   

   const expected={
     altered:/SATURATION_EXIT_ARCHIVE_MEMBER/,
     'missing-readback':/CAL9560_RELEASE_READBACK_MISSING/,
     'wrong-readback':/CAL9560_RELEASE_READBACK_BINDING/
   };
   assert.match(error.message,expected[row.case]);
   console.log(JSON.stringify({retained:row.case==='altered',readbackRejected:row.case!=='altered'}));
 }
}
run().catch(error=>{console.error(error);process.stdin.destroy();process.exitCode=1;});



