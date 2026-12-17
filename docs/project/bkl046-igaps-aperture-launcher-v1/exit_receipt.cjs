'use strict';

const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const sha=raw=>crypto.createHash('sha256').update(raw).digest('hex');

const mark='DSG_BKL046_IGAPS_APERTURE_TERMINAL_V1 ';
const reflected=['operation','requestId','reservation','subjectSha256','admissionBindingSha256',
                 'inputManifestSha256','pixInsightSha256','process'];
const id=['pid','creationFiletime','sessionId','windowId'];
const utf8=new TextDecoder('utf-8',{fatal:true});

function digest(raw,max) {
  assert(Buffer.isBuffer(raw)&&raw.length>0&&raw.length<=max,'IGAPS_EXIT_BYTE_RANGE');
  return sha(raw);
}

function terminal({context,consoleBytes,frameBytes,sealBytes,observed}) {
  const captureSha256=digest(frameBytes,32*1024*1024);
  const consoleSha256=digest(consoleBytes,1048576);
  const sealSha256=digest(sealBytes,131072);
  assert(sealSha256===context.sealSha256&&captureSha256===observed.captureSha256&&
    consoleSha256===observed.consoleSha256&&id.every(k=>context.process[k]===observed[k])&&
    observed.requestId===context.requestId&&observed.reservation===context.reservation,
    'IGAPS_EXIT_TERMINAL_OBSERVATION');
  const seal=JSON.parse(sealBytes);
  assert(seal.schema==='BKL046_IGAPS_APERTURE_RESULT_SEAL_V1'&&seal.caseCount===562&&
    seal.releaseAuthorized===false&&seal.pid===context.originalParent.pid&&
    seal.creationFiletime===context.originalParent.creationFiletime&&
    reflected.slice(0,6).every(k=>seal[k]===context[k]),'IGAPS_EXIT_TERMINAL_SEAL');
  const lines=utf8.decode(consoleBytes).split(/\r?\n/).map(line=>line.trim());
  const expected=mark+[context.requestId,context.reservation,context.subjectSha256,
    context.admissionBindingSha256,context.sealSha256].join(' ');
  assert.deepEqual(lines.filter(line=>line.startsWith(mark.trimEnd())),[expected],'IGAPS_EXIT_EXACT_CONSOLE_MARKER');
  return {captureSha256,consoleSha256,sealSha256};
}

function createExitSigner({context,privateKey,expectedPublic,contextBytes}) {
  assert(crypto.createPublicKey(privateKey).export({type:'spki',format:'der'}).toString('base64')===expectedPublic,
    'IGAPS_EXIT_WRONG_SIGNER');
  assert.deepEqual(JSON.parse(contextBytes),context,'IGAPS_EXIT_CONTEXT_BYTES');
  const snapshot=JSON.parse(contextBytes);
  const contextSha256=digest(contextBytes,8192);
  let approved, issued=false;

  return {
    confirmTerminal(options) {
      assert(!approved&&!issued,'IGAPS_EXIT_TERMINAL_ALREADY_CHECKED');
      approved=terminal({...options,context:snapshot});
      return {...approved};
    },
    issue({exit,registry,archive,sealedUtc,observedUtc,failurePresent}) {
      assert(approved&&!issued,'IGAPS_EXIT_ORDER');
      issued=true;
      assert(failurePresent===false&&exit.requestId===snapshot.requestId&&exit.reservation===snapshot.reservation&&
        id.every(k=>exit[k]===snapshot.process[k])&&exit.sameHandle===true&&exit.normalClose===true&&exit.code===0&&
        exit.captureSha256===approved.captureSha256&&exit.sealSha256===approved.sealSha256,
        'IGAPS_EXIT_OWNED_EXIT');
      assert(registry.originalParentStillOwned===true&&registry.reservationStillHeld===true&&
        registry.activeSha256===snapshot.activeSha256&&registry.originalSha256===snapshot.originalSha256,
        'IGAPS_EXIT_REGISTRY');
      const timeline=[snapshot.startedUtc,sealedUtc,exit.closedUtc,exit.exitedUtc,observedUtc].map(Date.parse);
      assert(timeline.every((v,i)=>Number.isFinite(v)&&(!i||timeline[i-1]<=v)),'IGAPS_EXIT_TIME_ORDER');
      const scope=Object.fromEntries(reflected.map(k=>[k,snapshot[k]]));
      const envelope={schema:'BKL046_IGAPS_APERTURE_POSTEXIT_ENVELOPE_V1',...scope,contextSha256,
        exit:Object.fromEntries([...id,'code','normalClose','sameHandle','closedUtc','exitedUtc'].map(k=>[k,exit[k]])),
        activeSha256:registry.activeSha256,originalSha256:registry.originalSha256,
        originalParentStillOwned:true,reservationStillHeld:true,sealedUtc,observedUtc,
        archiveBytes:archive.length,archiveSha256:digest(archive,48*1024*1024),...approved};
      const raw=Buffer.from(JSON.stringify(envelope));
      assert(raw.length<=8192,'IGAPS_EXIT_ENVELOPE_BYTES');
      return {bodyBase64:raw.toString('base64'),signature:crypto.sign(null,raw,privateKey).toString('base64')};
    }
  };
}

function readSignedExit(packet,peerPublic,expectedContextBytes) {
  const key=crypto.createPublicKey({key:Buffer.from(peerPublic,'base64'),type:'spki',format:'der'});
  assert(key.asymmetricKeyType==='ed25519','IGAPS_EXIT_KEY_TYPE');
  const raw=Buffer.from(packet.bodyBase64,'base64');
  const signature=Buffer.from(packet.signature,'base64');
  assert(raw.toString('base64')===packet.bodyBase64&&raw.length>0&&raw.length<=8192&&
    signature.toString('base64')===packet.signature&&crypto.verify(null,raw,key,signature),'IGAPS_EXIT_SIGNATURE');
  const context=JSON.parse(expectedContextBytes);
  const report=JSON.parse(raw);
  assert(report.schema==='BKL046_IGAPS_APERTURE_POSTEXIT_ENVELOPE_V1'&&
    report.contextSha256===digest(expectedContextBytes,8192),'IGAPS_EXIT_CONTEXT_PIN');
  for (const k of reflected) assert.deepEqual(report[k],context[k],'IGAPS_EXIT_CONTEXT:'+k);
  return {bytes:raw,sha256:sha(raw)};
}
module.exports={createExitSigner,readSignedExit};
