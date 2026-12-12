"use strict";
const {enter}=require("./bootstrap_entry.cjs");
const endpoint=require("./endpoint.cjs");
/* Test fixture passes policy only; context is received from the signed, single-use ticket. */
async function main(){
  if(process.argv.length!==3) throw Error("REPLICA_ENDPOINT_ARGUMENTS");
  const policy=JSON.parse(Buffer.from(process.argv[2],"base64"));
  await enter({policy,endpoint,input:process.stdin,output:process.stdout});
}
main().catch(error=>{console.error(error.message);process.exitCode=1;});