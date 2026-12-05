"use strict";

const assert=require("node:assert/strict");
const {spawn,execFileSync}=require("node:child_process");
const {createHash}=require("node:crypto");
const fs=require("node:fs");
const path=require("node:path");

const archive="U:/coordinatore-r4-bkl046";
const coordination="K:/DigitalStarGate/pixinsight-coordination-20261114-r1";
const output="//172.30.246.1/DSG-H-Codex$/coordinatore-r4-bkl046/BKL046-BN-native";
const ingress="BKL046-BN-caricamento-provider-v647/ingresso.cjs";
const pins={
   [ingress]:"3798ba3cef8f997489e2d024cffa8839a883e1935af22708b7f3230096782e75",
   "BKL046-BN-launcher-v638/worker.py":"3b7fee8016c07800187b2ca63f61534cd0c10ab8a28b5406eba4d3e39e45027e",
   "BKL046-BN-dossier-R4-v604/barriera.cjs":"a2bd116e428581a9468280f5c5e4d199f663430ab7b020bd81639da4c6715177",
   "BKL046-BN-dossier-R4-v604/archivia.py":"fd1fc79633a19b70288415cf1eb77f9fc863a4a1ea726abe6ca0805e924410d5",
   "BKL046-BN-rilettura-rilascio-v603/rileggi.py":"508b485bc363e82aaaf8ac51fade633a35dd67297a487a8e42bf9106f2c292d7",
   "BKL046-BN-chiusura-custode-v601/adattatore.cjs":"6e3be4adc6ffd10ef50d864dd7828d528ea9ada625f1d226595cb9196c864a78",
   "BKL046-BN-dossier-deployment-v643/osservatore-nativo.cjs":"6bfb8bffb43f2daf60c1a5c97551ab0b2890adc7b9942cf1f35d4f8d6d13b507",
   "BKL046-BN-peer-R4-v642/continuita.cjs":"42a48b5b1f4fdb0abed5edf0c2c178c0f18ae089fb0f21b9e78f1920ba0a86f9",
   "BKL046-BN-launcher-firma-v644/vincolo-finestra.cjs":"8cf9fd1c112d1acbd4d1d95b594a3aad46042f8a5bff3863deb5a530ca6fb3fe",
};
const nodePin="b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484";
const pythonPin="c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d";
const hash=raw=>createHash("sha256").update(raw).digest("hex");
const worker="BKL046-BN-launcher-v638/worker.py";
const dependenciesDir=path.dirname(path.dirname(path.dirname(process.execPath)));
const python=path.join(dependenciesDir,"python","python.exe");

function verifiedFile(root,name,pin) {
   const file=path.join(root,name);
   const item=fs.lstatSync(file);
   assert(item.isFile()&&!item.isSymbolicLink(),"INVALID_PINNED_FILE");
   assert.equal(hash(fs.readFileSync(file)),pin,"FILE_PIN_CHANGED: "+name);
   return file;
}

function source(name) {return verifiedFile(archive,name,pins[name]);}
function runtime() {
   assert.equal(process.env.COMPUTERNAME?.toUpperCase(),"DSG-SHARED");
   verifiedFile(path.dirname(process.execPath),path.basename(process.execPath),nodePin);
   verifiedFile(path.dirname(python),path.basename(python),pythonPin);
   for (const name of Object.keys(pins)) source(name);
}
function command(script,args,input,timeout) {
   return JSON.parse(execFileSync(python,["-I","-S","-B",script,...args],
      {input,windowsHide:true,timeout,maxBuffer:65536,stdio:["pipe","pipe","pipe"]}));
}

function preflight() {
   runtime();
   const result=command(source(worker),["audit",archive],null,30000);
   const reasons=[];
   if (!result.outputRootExists) reasons.push("BN_OUTPUT_ROOT_ABSENT");
   if (result.hostLockBusy) reasons.push("R4_HOST_LOCK_BUSY");
   if (result.activeReservation) reasons.push("R4_RESERVATION_RETAINED");
   const {measure,installedAnchor}=require(source(ingress));
   const measured=measure({archive,launcher:__filename,python,node:process.execPath,
      expectedNodeSha256:nodePin,expectedPythonSha256:pythonPin});
   assert.equal(measured.host,result.host);
   assert.equal(measured.session,result.session);
   const anchor=installedAnchor();
   if (!anchor) reasons.push("BN_INSTALLED_DEPLOYMENT_ANCHOR_ABSENT");
   return {anchor,measured,report:{...result,componentPinsVerified:Object.keys(pins).length+2,
      reasons,anchorPresent:Boolean(anchor),deploymentVerified:false,canAttemptDeploymentValidation:reasons.length===0,
      canRequestAdmission:false,admissionRequested:false,pixInsightStarted:false}};
}

function audit() {return preflight().report;}

async function startReviewed(requestBytes) {
   const {report,anchor,measured}=preflight();
   assert(report.canAttemptDeploymentValidation,report.reasons.join(","));
   const authority=require(source(ingress)).bindInstalled({archive,measured,anchor});
   // Only the installed, previously qualified authority can unseal a new request.
   // It must authenticate both review decisions and prove the same live peer is ready.
   const request=JSON.parse(requestBytes);
   assert.match(request.operation,/^[a-f0-9]{32}$/);
   const {startCapture}=require(source("BKL046-BN-dossier-R4-v604/barriera.cjs"));
   const {startOriginal}=require(source("BKL046-BN-chiusura-custode-v601/adattatore.cjs"));
   let stdout="", stderr="", windowGate;
   const state=path.join(coordination,"state");
   const outcomes=path.join(output,"r4-outcomes");
   return startCapture({request,requestBytes,python,startOriginal,
      async authenticateRequest(raw,data,pin) {
         const ready=await authority.verifyReviewsAndInteractivePeer(raw,data,pin);
         const {bindWindowGate}=require(source("BKL046-BN-launcher-firma-v644/vincolo-finestra.cjs"));
         windowGate=bindWindowGate({ready,boot:authority.boot,peerPublic:authority.peerPublic,
            operatorPublic:authority.operatorPublic,operatorPrivate:authority.operatorPrivate,
            continuity:require(source("BKL046-BN-peer-R4-v642/continuita.cjs"))});
         if(!fs.existsSync(outcomes)) fs.mkdirSync(outcomes);
         const claim=fs.openSync(path.join(outcomes,"request-"+data.operation+".json"),"wx");
         try {
            fs.writeFileSync(claim,JSON.stringify({operation:data.operation,requestSha256:pin}));
            fs.fsyncSync(claim);
         } finally {
            fs.closeSync(claim);
         }
      },
      startParent() {
         const child=spawn(python,["-I","-S","-B",source(worker),"parent",archive,
            request.operation,hash(requestBytes)],{windowsHide:true,stdio:["pipe","pipe","pipe","pipe"]});
         child.stdout.on("data",chunk=>{
            if(stdout.length<=8192) stdout+=chunk;
         });
         child.stderr.on("data",chunk=>{stderr=(stderr+chunk).slice(-4096);});
         return child;
      },
      async readBoundRecords(identity) {
         const active=fs.readFileSync(path.join(state,"active.json"));
         const {reservation}=JSON.parse(active);
         assert.match(reservation,/^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/);
         assert.equal(identity.callerPid,process.pid);
         assert(active.equals(fs.readFileSync(path.join(state,reservation+"-acquired.json"))));
         const original=fs.readFileSync(path.join(state,reservation+"-original.json"));
         const folder=path.join(output,request.operation+"-"+reservation);
         windowGate.assign({folder,operation:request.operation,reservation,active,original,identity});
         return {active,original};
      },
      async collectPostExit(scope) {
         assert(stdout.length>0&&stdout.length<=8192,"PARENT_RECEIPT_MISSING_OR_OVERSIZE: "+stderr);
         const record=JSON.parse(stdout);
         const {protocol,...observed}=record.scope;
         assert.equal(protocol,"BKL046_BN_PARENT_BARRIER_V1");
         assert.deepEqual(observed,scope);
         const verifiedWindow=await windowGate.verify({record});
         const result=command(source(worker),["custody",archive],stdout,180000);
         assert.equal(result.kind,"observed-candidate");
         assert.equal(result.verifiedXisfCount,24);
         const receipt=path.join(output,scope.operation+"-"+scope.reservation,"custody-before-release.json");
         assert.equal(hash(fs.readFileSync(receipt)),result.archiveSha256);
         return verifiedWindow.finish(result);
      },
      async finalizeR4(scope) {
         return command(source("BKL046-BN-dossier-R4-v604/archivia.py"),
            ["canonical",source("BKL046-BN-rilettura-rilascio-v603/rileggi.py"),outcomes],
            JSON.stringify(scope),30000);
      }
   });
}

if(require.main===module) {
   if(process.argv.length!==3||process.argv[2]!=="audit") {
      process.stderr.write("This candidate exposes only the read-only audit.\n");
      process.exitCode=2;
   } else {
      console.log(JSON.stringify(audit(),null,2));
   }
}
module.exports={audit,startReviewed};
