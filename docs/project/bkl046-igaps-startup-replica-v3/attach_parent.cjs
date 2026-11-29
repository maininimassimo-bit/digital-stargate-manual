'use strict';

const assert = require('node:assert/strict');
const {once} = require('node:events');
const path = require('node:path');
const {connect, parentBinding} = require('./parent_operator.cjs');
const {stageStartup} = require('./startup_deployment.cjs');

function attachParent({source, layout, readRegistry, signer, nonce,
  title, buildLaunchContext, verifyNativePostExit}) {
  assert(typeof title === 'string' && title.length > 0 && title.length <= 200 &&
    path.isAbsolute(layout.dispatchRoot), 'IGAPS_HOST_WINDOW_PROFILE');
  let session;
  let grant;
  let currentOwned;
  let native;
  let startup;
  let started;
  let startedUtc;

  function sameOriginal(owned) {
    assert(owned === currentOwned && owned.child.exitCode === null &&
      owned.child.signalCode === null, 'IGAPS_HOST_ORIGINAL');
  }

  const nativeHost = {
    async verifyLease(candidate, owned) {
      sameOriginal(owned);
      assert(candidate === grant, 'IGAPS_HOST_ADMISSION');
      const binding = parentBinding(grant, owned);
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

  };

  return {
    async observeNative(admitted, owned) {
      assert(!session, 'IGAPS_HOST_USED');
      grant = admitted;
      currentOwned = owned;
      const binding = await nativeHost.verifyLease(grant, owned);
      session = connect(owned, {...binding, signer, nonce});
      await session.send('OPEN', binding);
      startup = stageStartup({source, layout, grant});
      await nativeHost.verifyLease(grant, owned);
      startedUtc = new Date().toISOString();
      started = await session.send('START', {intentSha256: startup.intentSha256});
      assert(Number.isSafeInteger(started?.pid) && started.pid > 0 &&
        /^[1-9][0-9]{14,19}$/.test(started.creationFiletime) &&
        started.pid !== owned.identity.pid, 'IGAPS_HOST_NATIVE_IDENTITY');
      return buildLaunchContext(grant, owned, {...startup,
        nativePeer: {pid: started.pid, creationFiletime: started.creationFiletime}});
    },

    ticketRoot(candidate) {
      assert(candidate === grant && started, 'IGAPS_HOST_TICKET_ORDER');
      return startup.runDir;
    },

    async verifyPostExit({ticket, grant: admitted, owned}) {
      assert(admitted === grant && ticket.requestId === grant.requestId &&
        ticket.reservation === grant.reservation && /^[a-f0-9]{64}$/.test(ticket.ticketSha256) &&
        !native, 'IGAPS_HOST_STARTUP_TICKET');
      await nativeHost.verifyLease(grant, owned);
      native = Object.freeze(await session.send('SELECT', {title}));
      assert(native.pid === started.pid && native.creationFiletime === started.creationFiletime &&
        Number.isSafeInteger(native.sessionId) && native.sessionId > 0 &&
        /^0x[0-9a-f]{1,16}$/.test(native.windowId), 'IGAPS_HOST_NATIVE_WINDOW');
      return verifyNativePostExit({ticket, grant, owned, window: native, startedUtc,
        dispatch: {status: 'STARTUP_TICKET_PUBLISHED'},
        verifyLease: () => nativeHost.verifyLease(grant, owned),
        async observeTerminal(context) {
          await nativeHost.verifyLease(grant, owned);
          return session.send('TERMINAL', {context});
        }
      });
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
