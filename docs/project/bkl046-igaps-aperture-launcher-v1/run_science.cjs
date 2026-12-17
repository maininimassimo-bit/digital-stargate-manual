'use strict';

const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const path = require('node:path');
const {makePostExit} = require('./native_postexit.cjs');
const {createPublisher} = require('./publish_archive.cjs');
const {runWithParent} = require('./run_with_parent.cjs');

function runScience({runtime, archiveRoots, waitMs, ...launcher}) {
  const {authorization, parent, layout} = launcher;
  assert(runtime.python === parent.python && runtime.pythonSha256 === parent.pythonSha256 &&
    runtime.oracle === path.join(layout.kit, 'oracolo.json') &&
    runtime.manifest === path.join(layout.kit, 'manifest-calcolo.json') && runtime.modules === layout.moduleDir,
    'IGAPS_SCIENCE_RUNTIME_SCOPE');
  const signer = authorization.signer;
  const publicKey = crypto.createPublicKey(signer).export({type: 'spki', format: 'der'}).toString('base64');
  const verifyNativePostExit = makePostExit({layout, runtime,
    signer, publicKey, waitMs});
  return runWithParent({...launcher, verifyNativePostExit, publishArchive: createPublisher(archiveRoots)});
}

module.exports = {runScience};