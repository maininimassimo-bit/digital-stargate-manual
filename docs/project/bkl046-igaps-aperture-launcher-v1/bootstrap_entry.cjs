'use strict';
const {consume}=require('./ticket.cjs');
const {serveCanonicalAperture}=require('./aperture_r4.cjs');

async function enter({policy,input,output}) {
  const authenticated=consume(policy);
  const launchContext={config:authenticated.config,inputRoot:authenticated.kit,
    outputRoot:authenticated.root};
  return serveCanonicalAperture({input,output,launchContext});
}
module.exports={enter};