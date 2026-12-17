'use strict';

const assert=require('node:assert/strict');
const path=require('node:path');
const {connect}=require('./lease_channel.cjs');
const {serveAperturePipe}=require('./aperture_endpoint.cjs');

const canonical='K:\\DigitalStarGate\\pixinsight-coordination-20261114-r1';

async function serveOwnedAperture({input,output,launchContext,openLease}) {
  const {config, inputRoot, outputRoot}=launchContext;
  const {binding}=config;
  assert(binding.nativePeer?.pid===process.ppid,'IGAPS_APERTURE_ENDPOINT_WRONG_PARENT');
  const lease=openLease(config);
  try {
    await serveAperturePipe({input,output,config:{inputRoot,outputRoot,binding,
      verifyCurrent:lease.verifyCurrent}});
  } finally {
    lease.close();
  }
}

async function serveCanonicalAperture(options) {
  const config=options.launchContext.config;
  assert(config.coordinator===path.join(canonical,'coordinator.py') &&
    config.state===path.join(canonical,'state') &&
    config.server===path.join(__dirname,'lease_server.py') &&
    config.witness===path.join(__dirname,'lease_witness.py') &&
    config.helpers===__dirname,'IGAPS_APERTURE_ENDPOINT_CANONICAL_SCOPE');
  return serveOwnedAperture({...options,openLease:connect});
}

module.exports={serveCanonicalAperture,serveOwnedAperture};
