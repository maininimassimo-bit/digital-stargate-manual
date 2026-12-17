"use strict";
const {serve}=require("./endpoint.cjs");
/* Test fixture entry. A production entry obtains the launchContext from verified ticket custody. */
async function main(){
  if(process.argv.length!==3) throw Error("REPLICA_ENDPOINT_ARGUMENTS");
  const launchContext=JSON.parse(Buffer.from(process.argv[2],"base64"));
  await serve({input:process.stdin,output:process.stdout,launchContext});
}
main().catch(error=>{console.error(error.message);process.exitCode=1;});