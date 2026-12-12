'use strict';
const {consume}=require('./ticket.cjs');

async function enter({policy, endpoint, input, output}) {
  if (typeof endpoint?.serve!=='function') throw Error('IGAPS_BOOTSTRAP_ENDPOINT');
  const launchContext=consume(policy);
  return endpoint.serve({input,output,launchContext});
}
module.exports={enter};
