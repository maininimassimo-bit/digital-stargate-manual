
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
 const frameBytes=Buffer.from('window observation fixture');
 const consoleBytes=Buffer.from(mark+[context.requestId,context.reservation,context.subjectSha256,
   context.admissionBindingSha256,context.inventorySha256].join(' ')+'\n');
 const observed={...context.process,requestId:context.requestId,reservation:context.reservation,
   captureSha256:sha(frameBytes),consoleSha256:sha(consoleBytes)};
 const signer=createExitSigner({context,privateKey,expectedPublic:peerPublic,contextBytes});
 signer.confirmTerminal({frameBytes,consoleBytes,sealBytes:load('seal'),observed});
 const realArchive=load('archive');
 const packet=signer.issue({archive:realArchive,sealedUtc:row.sealedUtc,observedUtc:row.observedUtc,failurePresent:false,
   registry:{activeSha256:context.activeSha256,originalSha256:context.originalSha256,
     originalParentStillOwned:true,reservationStillHeld:true},
   exit:{...observed,sealSha256:context.sealSha256,sameHandle:true,normalClose:true,code:0,
     closedUtc:row.closedUtc,exitedUtc:row.exitedUtc}});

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
   console.log(JSON.stringify(result));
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


