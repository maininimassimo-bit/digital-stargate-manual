"use strict";
const assert=require("node:assert/strict");
const crypto=require("node:crypto");
const {query,serveOnce,randomPipe}=require("./canale.cjs");
(async()=>{
  const keys=crypto.generateKeyPairSync("ed25519");
  const expected={operation:"1".repeat(32),requestSha256:"2".repeat(64),planSha256:"3".repeat(64),
     boot:"4".repeat(64),session:2};
  let probes=0;
  const name=randomPipe();
  const server=await serveOnce({name,expected,signingKey:keys.privateKey,probe:async()=>++probes===1});
  const body={schema:"BKL046_BN_PEER_CHALLENGE_V1",scope:"BKL-046/BACKGROUND_NEUTRALIZATION/1719",
     ...expected,nonce:"5".repeat(64),expiresUtc:new Date(Date.now()+10000).toISOString()};
  const pack=value=>Buffer.from(JSON.stringify(value));
  try {
     await assert.rejects(query(name,pack({...body,session:1}),AbortSignal.timeout(2000)));
     assert.equal(server.consumed(),false);
     const packet=JSON.parse(await query(name,pack(body),AbortSignal.timeout(2000)));
     assert(crypto.verify(null,pack(packet.body),keys.publicKey,Buffer.from(packet.signature,"base64")));
     assert.equal(server.consumed(),true);
     await assert.rejects(query(name,pack(body),AbortSignal.timeout(2000)));
     assert.equal(probes,1);
     console.log(JSON.stringify({pipeLive:true,wrongEnrollmentRefused:true,replayRefused:true,probes}));
  } finally {await server.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});
