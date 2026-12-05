'use strict';

const assert = require('node:assert/strict');
const path = require('node:path');
const {parentBinding} = require('./parent_operator.cjs');

function launchContext({layout, bundle, paths}, grant, owned, prepared) {
  const {root, kit, dispatchRoot, moduleDir} = layout;
  assert(path.join(dispatchRoot, grant.requestId) === prepared.runDir &&
    moduleDir === bundle && [root, kit, dispatchRoot, bundle, paths.python,
      paths.coordinator, paths.state].every(path.isAbsolute), 'IGAPS_CONTEXT_LAYOUT');
  const nativePeer = prepared.nativePeer;
  assert(Number.isSafeInteger(nativePeer.pid) && nativePeer.pid > 0 &&
    /^[1-9][0-9]{14,19}$/.test(nativePeer.creationFiletime) &&
    nativePeer.pid !== owned.identity.pid, 'IGAPS_CONTEXT_NATIVE_IDENTITY');
  const approved = parentBinding(grant, owned);
  const binding = {...approved, pid: approved.originalParent.pid,
    creationFiletime: approved.originalParent.creationFiletime, nativePeer};
  return {root, kit, config: {binding, exe: paths.python, coordinator: paths.coordinator,
    server: path.join(bundle, 'lease_server.py'), helpers: bundle,
    witness: path.join(bundle, 'lease_witness.py'), state: paths.state}};
}
module.exports = {launchContext};
