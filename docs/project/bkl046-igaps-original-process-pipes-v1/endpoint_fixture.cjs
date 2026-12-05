'use strict';
const fs=require('node:fs');
const {serve}=require('./endpoint.cjs');
const {stdin,stdout}=process;

async function main() {
  const launch=fs.createReadStream(null,{fd:3,autoClose:true});
  let chunks=[], length=0;
  for await (const bytes of launch) {
    length+=bytes.length;
    if (length>16384) throw Error('IGAPS_ENDPOINT_FIXTURE_BOOTSTRAP_SIZE');
    chunks.push(bytes);
  }
  const launchContext=JSON.parse(Buffer.concat(chunks).toString('utf8'));
  await serve({input:stdin,output:stdout,launchContext});
}
main().catch(error=>{console.error(error.message);process.exitCode=1;});
