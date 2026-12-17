"use strict";
const assert=require("node:assert/strict");
const crypto=require("node:crypto");
const fs=require("node:fs");
const path=require("node:path");
const {createRequire}=require("node:module");
const {execFileSync}=require("node:child_process");
const {runDecamPjsrStages}=require("./pipe-attestazione.js");
const source="O:/BKL046-MARS-DECam-produttore-ponte-v347/collauda.cjs";
const bytes=fs.readFileSync(source);
assert.equal(crypto.createHash("sha256").update(bytes).digest("hex"),
   "920373c76392aedd515a6665190fc97b81f2d2212c26e49df5976b3a7b40a843");
const text=bytes.toString("utf8");
const fixtureCode=text.slice(0,text.indexOf("const good=fixture(null);"))
   .replace('reservation:"fixture"', 'reservation:"a876f9f3-37ee-4ac5-ac33-375aeba58942"')
   .replace("return {protocol,seen};","return {protocol,seen,trans,remote,channel};");
const fixture=new Function("require","__dirname",fixtureCode+"\nreturn fixture;")
   (createRequire(source),path.dirname(source));
const endpoint="\\\\.\\pipe\\BKL046-MARS-PIPE-"+"a".repeat(32);
const generate=[
   "import hashlib, json, pathlib, sys",
   "p=pathlib.Path('O:/BKL046-MARS-DECam-consenso-pipe-20261203/duplex.py')",
   "raw=p.read_bytes()",
   "assert hashlib.sha256(raw).hexdigest()=='f40d86a5807d55c04c9ad7c6d295e6427d81202a6eb964f14c6c1473088c4e63'",
   "ns={}",
   "exec(compile(raw,str(p),'exec'),ns)",
   "plan=json.loads(sys.argv[1])",
   "class Writer:",
   "    def send_bytes(self,payload): sys.stdout.buffer.write(payload)",
   "class Listener:",
   "    def accept(self,_): return Writer()",
   "class Peer:",
   "    def authenticate(self,*_,**kwargs): pass",
   "    def check_continuation(self,_): pass",
   "duplex=ns['DuplexAttestation'](Listener(),Peer(),nonce=plan['nonce'],descriptor_sha256=plan['descriptorSha256'])",
   "reply=bytes.fromhex(sys.argv[2])",
   "duplex.authenticate(dict(plan['scope'],field='Orion',invocation=plan['fields']['Orion']['invocation']),reply)",
   "packet=dict(plan['scope'],nonce=plan['nonce'],descriptorSha256=plan['descriptorSha256'],decision='MODEL_REVIEWED',stage=1,nextStage=2,replySha256=hashlib.sha256(reply).hexdigest())",
   "duplex.publish_acceptance(packet)",
].join("\n");
function frame(body) {
   return Buffer.from(body.length.toString(16).padStart(4,"0")+body,"ascii");
}
const results=[];
for(const [mode,expected] of [
   ["valid",null],
   ["short-prefix",/ACCEPTANCE_SHORT_READ/],
   ["oversize",/ACCEPTANCE_LENGTH/],
   ["short-body",/ACCEPTANCE_SHORT_READ/],
   ["wrong-digest",/ACCEPTANCE_BINDING/],
   ["repeated-key",/ACCEPTANCE_BINDING/],
   ["wrong-stage",/ACCEPTANCE_BINDING/],
   ["read-error",/FIXTURE_READ_ERROR/],
]){
   const f=fixture(null);
   f.trans.fields.Orion.mgc.setting.fixed=true;
   let input, opens=0, closes=0, sends=0;
   const reads=[];
   const publish=f.channel.publishReply;
   f.channel.publishReply=function(n,reply){
      const ack=publish(n,reply);
      if(n===1){
         const payload=Buffer.from(JSON.stringify(reply),"ascii").toString("hex");
         input=execFileSync(process.env.DSG_TEST_PYTHON,
            ["-I","-S","-B","-c",generate,JSON.stringify(f.trans),payload],{timeout:5000});
         const body=input.subarray(4).toString("ascii");
         assert.equal(JSON.parse(body).replySha256,ack.replySha256);
         if(mode==="short-prefix")input=input.subarray(0,3);
         if(mode==="oversize")input=Buffer.from("0801","ascii");
         if(mode==="short-body")input=input.subarray(0,-1);
         if(mode==="wrong-digest")input=frame(body.replace(ack.replySha256,"0".repeat(64)));
         if(mode==="repeated-key")input=frame('{"stage":1,'+body.slice(1));
         if(mode==="wrong-stage")input=frame(body.replace('"nextStage":2','"nextStage":3'));
      }
      return ack;
   };
   globalThis.DataType_ByteArray=63;
   globalThis.ByteArray={stringToUTF8:Buffer.from.bind(Buffer)};
   globalThis.File=class {
      openForReadWrite(name){assert.equal(name,endpoint);++opens;}
      write(){++sends;}
      flush(){}
      read(type,size){
         assert.equal(type,63);
         reads.push(size);
         if(mode==="read-error")throw Error("FIXTURE_READ_ERROR");
         const out=input.subarray(0,size);
         input=input.subarray(size);
         return out;
      }
      close(){++closes;}
   };
   const run=()=>runDecamPjsrStages(f.trans,f.remote,f.channel,endpoint);
   if(expected){
      assert.throws(run,expected);
      assert.deepEqual(f.seen.spfc,["Orion"]);
   }else{
      assert.deepEqual(run(),["MODEL_READ_BACK","NATIVE_CAUSE_UNPROVEN"]);
      assert.deepEqual(f.seen.spfc,["Orion","M20"]);
   }
   assert.deepEqual([opens,closes,sends],[1,1,expected?1:2]);
   assert.equal(reads[0],4);
   results.push({case:mode,readSizes:reads,spfc:f.seen.spfc,sameFileHandle:true});
}
process.stdout.write(JSON.stringify({cases:results,actualPythonDuplexSerializer:true,pjsrFileSimulated:true,
   canonicalAdmissionRequested:false,pixInsightStarted:false,scientificClosures:0})+"\n");