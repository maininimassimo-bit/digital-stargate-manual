const fs=require('node:fs');

const archive=fs.readFileSync(process.argv[2]);
const members=archiveMembers(archive);
const raw=members.get('binding.json');
const sealBytes=members.get('numerical-seal.json');
const binding=JSON.parse(raw);
const seal=JSON.parse(sealBytes);
const context={...binding,operation:'BKL046_SATURATION_CAL9560_DSG_SHARED_001',
  pixInsightSha256:'e'.repeat(64),process:{pid:binding.pid,creationFiletime:binding.creationFiletime,
    sessionId:2,windowId:'0x4455'},startedUtc:'2026-12-01T10:00:00Z',
  storageBindingSha256:sha(raw),sealSha256:sha(sealBytes),inventorySha256:seal.manifestSha256,
  activeSha256:'1'.repeat(64),originalSha256:'2'.repeat(64)};
const {privateKey,publicKey}=crypto.generateKeyPairSync('ed25519');
const expectedPublic=publicKey.export({format:'der',type:'spki'}).toString('base64');
const make=value=>createExitSigner({context:value,privateKey,expectedPublic,contextBytes:Buffer.from(JSON.stringify(value))});
const setup=value=>{
  const signer=make(value);
  const consoleBytes=Buffer.from(mark+[value.requestId,value.reservation,value.subjectSha256,
    value.admissionBindingSha256,value.inventorySha256].join(' ')+'\n');
  const frameBytes=Buffer.from('neutral synthetic frame');
  const observed={...value.process,requestId:value.requestId,reservation:value.reservation,
    captureSha256:sha(frameBytes),consoleSha256:sha(consoleBytes)};
  signer.confirmTerminal({consoleBytes,frameBytes,sealBytes,observed});
  const exit={...observed,sealSha256:value.sealSha256,sameHandle:true,normalClose:true,code:0,
    closedUtc:'2026-12-01T10:00:02Z',exitedUtc:'2026-12-01T10:00:03Z'};
  const registry={activeSha256:value.activeSha256,originalSha256:value.originalSha256,
    originalParentStillOwned:true,reservationStillHeld:true};
  return {signer,args:{exit,registry,archive,sealedUtc:'2026-12-01T10:00:01Z',
    observedUtc:'2026-12-01T10:00:04Z',failurePresent:false}};
};
const good=setup(context);
const packet=good.signer.issue(good.args);
const expected=Buffer.from(JSON.stringify(context));
assert.equal(JSON.parse(readSignedExit(packet,expectedPublic,expected,archive).bytes).archiveSha256,sha(archive));
const other={...context,reservation:'50000000-1000-4000-9000-000000000001'};
const mixed=setup(other);
assert.throws(()=>mixed.signer.issue(mixed.args),/SATURATION_EXIT_ARCHIVE_BINDING/);
const changed=Buffer.from(archive);
changed[50]^=1;
const altered=setup(context);
assert.throws(()=>altered.signer.issue({...altered.args,archive:changed}),/SATURATION_EXIT_ARCHIVE_MEMBER/);
assert.throws(()=>readSignedExit(packet,expectedPublic,expected,changed),/SATURATION_EXIT_ARCHIVE_MEMBER/);
const trailing=Buffer.concat([archive,Buffer.from('x')]);
const extra=setup(context);
assert.throws(()=>extra.signer.issue({...extra.args,archive:trailing}),/SATURATION_EXIT_ARCHIVE_DIRECTORY/);
console.log(JSON.stringify({canonicalReplicaArchiveAccepted:true,mismatchedReservationRefused:true,
  changedMemberRefusedBySignerAndVerifier:true,trailingDataRefused:true,syntheticWindowAndKey:true,productionRelease:false}));
