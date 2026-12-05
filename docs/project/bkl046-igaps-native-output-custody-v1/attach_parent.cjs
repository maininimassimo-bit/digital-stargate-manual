'use strict';

const assert = require('node:assert/strict');
const {once} = require('node:events');
const path = require('node:path');
const {connect, parentBinding} = require('./parent_operator.cjs');
const {launcherHooks} = require('./launcher_hooks.cjs');

function attachParent({source, layout, readRegistry, signer, nonce, inventorySha256,
  title, selector, buildLaunchContext, verifyNativePostExit}) {
  assert(typeof title === 'string' && title.length > 0 && title.length <= 200 && selector &&
    path.isAbsolute(layout.dispatchRoot), 'IGAPS_HOST_WINDOW_PROFILE');
  const control = Object.freeze({...selector});
  let session;
  let grant;
  let currentOwned;
  let native;
  let startedUtc;

  function sameOriginal(owned) {
    assert(owned === currentOwned && owned.child.exitCode === null &&
      owned.child.signalCode === null, 'IGAPS_HOST_ORIGINAL');
  }

  const nativeHost = {
    async verifyLease(candidate, owned) {
      sameOriginal(owned);
      assert(candidate === grant, 'IGAPS_HOST_ADMISSION');
      const binding = parentBinding(grant, owned, inventorySha256);
      const now = await readRegistry(owned.identity);
      assert.equal(now.reservation, binding.reservation, 'IGAPS_HOST_RESERVATION');
      assert.equal(now.operation, binding.operation, 'IGAPS_HOST_OPERATION');
      assert.equal(now.commonR4ManifestSha256, binding.commonR4ManifestSha256, 'IGAPS_HOST_R4');
      const {originalParent, operatorPid, guardianPid, activeSha256, originalSha256} = binding;
      assert.deepEqual({originalParent: now.originalParent, operatorPid: now.operatorPid,
        guardianPid: now.guardianPid, activeSha256: now.activeSha256, originalSha256: now.originalSha256},
      {originalParent, operatorPid, guardianPid, activeSha256, originalSha256}, 'IGAPS_HOST_LEASE_CHANGED');
      return binding;
    },

    async startCleanOwnedNative(admitted, owned) {
      assert(!session, 'IGAPS_HOST_USED');
      grant = admitted;
      currentOwned = owned;
      const binding = await nativeHost.verifyLease(grant, owned);
      session = connect(owned, {...binding, signer, nonce});
      await session.send('OPEN', binding);
      startedUtc = new Date().toISOString();
      const started = await session.send('START', {});
      const selected = await session.send('SELECT', {title});
      assert(selected.pid === started.pid && selected.creationFiletime === started.creationFiletime &&
        selected.pid !== owned.identity.pid, 'IGAPS_HOST_NATIVE_WINDOW');
      native = Object.freeze({...selected});
    },

    observeOwnedNative(owned) {
      sameOriginal(owned);
      return native;
    },

    async submitOwnedCommand({intentBytes, intentSha256, recheck}) {
      sameOriginal(currentOwned);
      await recheck();
      return session.send('DISPATCH', {
        intentBase64: intentBytes.toString('base64'), intentSha256, selector: control
      });
    },

    buildLaunchContext
  };

  const hooks = launcherHooks({source, layout, nativeHost,
    verifyNativePostExit: evidence => verifyNativePostExit({...evidence, window: native, startedUtc,
      verifyLease: () => nativeHost.verifyLease(evidence.grant, evidence.owned),
      async observeTerminal(context) {
        await nativeHost.verifyLease(evidence.grant, evidence.owned);
        return session.send('TERMINAL', {context});
      }
    })
  });

  return {
    ...hooks,
    ticketRoot(candidate) {
      assert(candidate === grant && native, 'IGAPS_HOST_TICKET_ORDER');
      return path.join(layout.dispatchRoot, candidate.requestId);
    },
    async finishOriginal(owned, stored, candidate) {
      await nativeHost.verifyLease(candidate, owned);
      const finished = await session.send('FINISH', stored);
      assert(finished?.copiesVerified === 2 && finished.archiveSha256 === stored.archiveSha256 &&
        finished.receiptSha256 === stored.receiptSha256, 'IGAPS_HOST_READBACK');
      const child = owned.child;
      if (child.exitCode === null && child.signalCode === null)
        await once(child, 'exit', {signal: AbortSignal.timeout(15000)});
      assert(child.exitCode === 0 && child.signalCode === null, 'IGAPS_HOST_ORIGINAL_EXIT');
    }
  };
}

module.exports = {attachParent};
