'use strict';

const assert=require('node:assert/strict');
const {createDeployment}=require('./deployment.cjs');

// Connects the reviewed host capabilities to launcher.cjs. This module does
// not provide an authority, request a lease, or select any existing instance.
function launcherHooks({source,layout,nativeHost,verifyNativePostExit}) {
  const deployed=createDeployment({source,layout,
    verifyLease:(grant,owned)=>nativeHost.verifyLease(grant,owned),
    observeProcess:owned=>nativeHost.observeOwnedNative(owned),
    placeDispatch:options=>nativeHost.submitOwnedCommand(options)});
  let started=false;
  return {
    async observeNative(grant,owned) {
      assert(!started&&grant?.status==='ADMITTED'&&owned?.child&&owned.child.exitCode===null,
        'IGAPS_HOOK_ORIGINAL_NOT_ADMITTED');
      started=true;
      await nativeHost.startCleanOwnedNative(grant,owned);
      const prepared=await deployed.prepareNative(grant,owned);
      return nativeHost.buildLaunchContext(grant,owned,prepared);
    },
    async verifyPostExit({ticket,grant,owned}) {
      const sent=await deployed.dispatch(ticket);
      assert(sent.status==='DISPATCH_QUEUED_AWAIT_NATIVE_TERMINAL','IGAPS_HOOK_DISPATCH');
      return verifyNativePostExit({ticket,grant,owned,dispatch:sent});
    }
  };
}
module.exports={launcherHooks};
