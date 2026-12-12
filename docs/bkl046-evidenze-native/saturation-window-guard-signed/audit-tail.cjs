
const fs=require('node:fs');
const path=require('node:path');
const root=process.argv[2];
const read=name=>fs.readFileSync(path.join(root,name));
const context=read('context.json');
const signed=JSON.parse(read('signed-packet.json'));
const archive=read('numerical.zip');
const publicKey=read('peer-public.txt').toString('ascii');
const verified=readSignedExit(signed,publicKey,context,archive);
const evidence=JSON.parse(verified.bytes);
const exit=JSON.parse(read('exit.json'));
const released=JSON.parse(read('r4-released.json'));
const originalRaw=read('original-replica.json');
const original=JSON.parse(originalRaw,(key,value,token)=>key==='creationFiletime'?token.source:value);
assert(id.every(key=>exit[key]===evidence.exit[key]),'REPLAY_EXIT_IDENTITY');
assert(original.pid===exit.pid&&original.creationFiletime===exit.creationFiletime,'REPLAY_ORIGINAL_IDENTITY');
assert(sha(originalRaw)===evidence.originalSha256&&
  sha(read('acquired-replica.json'))===evidence.activeSha256,'REPLAY_ORIGINAL_RECORDS');
assert(sha(read('frame.bmp'))===evidence.captureSha256&&sha(read('console.txt'))===evidence.consoleSha256,'REPLAY_CAPTURE_PIN');
assert(released.reservation===evidence.reservation&&released.operation===evidence.operation&&
  released.parentExitCode===0&&Date.parse(released.releasedUTC)>=Date.parse(exit.exitedUtc),'REPLAY_RELEASE');
console.log(JSON.stringify({signatureVerified:true,archiveAndCapturedBytesVerified:true,originalReceiptVerified:true,
  positiveReleaseVerified:true,pixInsightStarted:false,bodySha256:verified.sha256,archiveSha256:sha(archive)}));

