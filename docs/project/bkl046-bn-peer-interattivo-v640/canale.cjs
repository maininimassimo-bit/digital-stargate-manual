"use strict";

const assert=require("node:assert/strict");
const net=require("node:net");
const crypto=require("node:crypto");
const LIMIT=8192;
const scope="BKL-046/BACKGROUND_NEUTRALIZATION/1719";
const encode=x=>Buffer.from(JSON.stringify(x));
const sha=raw=>crypto.createHash("sha256").update(raw).digest("hex");

function pipeId(name) {
   assert.match(name,/^\\\\\.\\pipe\\BKL046-BN-[a-f0-9]{64}$/);
   return name;
}
function exactFrame(buf) {
   assert(buf.length>0&&buf.length<=LIMIT,"BN_PEER_FRAME_SIZE");
   const msg=JSON.parse(buf);
   assert(encode(msg).equals(buf),"BN_PEER_NONCANONICAL_FRAME");
   return msg;
}
function consume(socket,limit) {
   return new Promise((resolve,reject)=>{
      let raw=Buffer.alloc(0);
      let finished=false;
      socket.on("data",chunk=>{
         if(finished||raw.length+chunk.length>limit+1) {
            socket.destroy(Error("BN_PEER_FRAME_SIZE"));
            return;
         }
         raw=Buffer.concat([raw,chunk]);
         const separator=raw.indexOf(10);
         if(separator===-1) return;
         if(separator!==raw.length-1) {
            socket.destroy(Error("BN_PEER_MULTIPLE_FRAMES"));
            return;
         }
         finished=true;
         resolve(raw.subarray(0,-1));
      });
      socket.once("end",()=>reject(Error("BN_PEER_FRAME_INCOMPLETE")));
      socket.once("error",reject);
      socket.once("close",()=>reject(Error("BN_PEER_SOCKET_CLOSED")));
   });
}
function date(value) {
   const ms=Date.parse(value);
   assert(Number.isSafeInteger(ms)&&new Date(ms).toISOString()===value,"BN_PEER_DATE");
   return ms;
}
function checkedChallenge(raw,expected,now) {
   const body=exactFrame(raw);
   const fields=["schema","scope","operation","requestSha256","planSha256","boot","session","nonce","expiresUtc"];
   assert.deepEqual(Object.keys(body).sort(),fields.sort(),"BN_PEER_CHALLENGE_SHAPE");
   assert.equal(body.schema,"BKL046_BN_PEER_CHALLENGE_V1");
   assert.equal(body.scope,scope);
   for(const name of ["operation","requestSha256","planSha256","boot","session"])
      assert.equal(body[name],expected[name],"BN_PEER_WRONG_ENROLLMENT");
   assert.match(body.nonce,/^[a-f0-9]{64}$/);
   assert(now<date(body.expiresUtc)&&date(body.expiresUtc)<=now+15250,"BN_PEER_CHALLENGE_STALE");
   return body;
}

async function serveOnce({name,expected,signingKey,probe,onReject=()=>{},now=Date.now}) {
   pipeId(name);
   assert.equal(signingKey.asymmetricKeyType,"ed25519");
   const enrollment=Object.freeze(structuredClone(expected));
   let accepted=false;
   const connections=new Set();
   const server=net.createServer({allowHalfOpen:true},socket=>{
      if(accepted||connections.size>=4){socket.destroy();return;}
      connections.add(socket);
      socket.once("close",()=>connections.delete(socket));
      socket.setTimeout(15000,()=>socket.destroy());
      (async()=>{
         const raw=await consume(socket,LIMIT);
         const body=checkedChallenge(raw,enrollment,now());
         assert(!accepted,"BN_PEER_CHALLENGE_ALREADY_CONSUMED");
         accepted=true;
         const ready=await probe(Object.freeze({...body}));
         assert.equal(ready,true,"BN_PEER_CAPTURE_UNAVAILABLE");
         const observed=now();
         assert(observed<date(body.expiresUtc),"BN_PEER_CHALLENGE_STALE");
         const response={schema:"BKL046_BN_PEER_READY_V1",scope,challengeSha256:sha(raw),
            operation:body.operation,requestSha256:body.requestSha256,boot:body.boot,session:body.session,
            observedUtc:new Date(observed).toISOString(),captureReady:true};
         const signature=crypto.sign(null,encode(response),signingKey).toString("base64");
         socket.end(Buffer.concat([encode({body:response,signature}),Buffer.from("\n")]));
      })().catch(error=>{
         socket.destroy();
         onReject(error);
      });
   });
   await new Promise((resolve,reject)=>{
      server.once("error",reject);
      server.listen(name,resolve);
   });
   return {
      async close() {
         for(const socket of connections) socket.destroy();
         await new Promise((resolve,reject)=>server.close(error=>error?reject(error):resolve()));
      },
      consumed(){return accepted;}
   };
}

async function query(name,raw,signal) {
   pipeId(name);
   exactFrame(raw);
   const socket=net.createConnection({path:name,allowHalfOpen:true,signal});
   const received=consume(socket,LIMIT);
   socket.once("connect",()=>socket.write(Buffer.concat([raw,Buffer.from("\n")])));
   try {
      const result=await received;
      exactFrame(result);
      return result;
   } finally {
      socket.destroy();
   }
}

function randomPipe() {
   return "\\\\.\\pipe\\BKL046-BN-"+crypto.randomBytes(32).toString("hex");
}

module.exports={serveOnce,query,randomPipe};
