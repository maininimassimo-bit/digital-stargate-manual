'use strict';

const assert = require('node:assert/strict');
const {attachParent} = require('./attach_parent.cjs');
const {run} = require('./launcher.cjs');
const {makeParentStart} = require('./start_parent.cjs');

function runWithParent({authorization, claimsRoot, startOriginal, readRegistry, onRetained,
  parent, layout, source, nonce, inventorySha256, title, selector,
  buildLaunchContext, verifyNativePostExit, publishArchive, clock}) {
  assert(parent.subjectSha256 === source.subjectSha256 &&
    parent.subjectSha256 === authorization.expected.subjectSha256 &&
    layout.root === authorization.expected.root &&
    layout.kit === authorization.expected.kit, 'IGAPS_RUN_SUBJECT_OR_LAYOUT');
  const hooks = attachParent({source, layout, readRegistry, signer: authorization.signer,
    nonce, inventorySha256, title, selector, buildLaunchContext, verifyNativePostExit});
  return run({...hooks, authorization, claimsRoot, python: parent.python,
    startOriginal, startScientificParent: makeParentStart(parent),
    readRegistry, publishArchive, onRetained, clock});
}

module.exports = {runWithParent};