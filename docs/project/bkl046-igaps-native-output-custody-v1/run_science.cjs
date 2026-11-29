'use strict';

const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const path = require('node:path');
const {makePostExit} = require('./native_postexit.cjs');
const {createPublisher} = require('./publish_archive.cjs');
const {runWithParent} = require('./run_with_parent.cjs');

function runScience({runtime, freezeScript, freezeSha256, archiveRoots, waitMs, ...launcher}) {
  const {authorization, parent, layout} = launcher;
  assert(runtime.python === parent.python && runtime.pythonSha256 === parent.pythonSha256 &&
    runtime.kit === layout.kit &&
    runtime.deps === path.join(path.dirname(runtime.python), 'Lib', 'site-packages'),
    'IGAPS_SCIENCE_RUNTIME_SCOPE');
  const signer = authorization.signer;
  const publicKey = crypto.createPublicKey(signer).export({type: 'spki', format: 'der'}).toString('base64');
  const verifyNativePostExit = makePostExit({layout, runtime, freezeScript, freezeSha256,
    signer, publicKey, waitMs});
  return runWithParent({...launcher, verifyNativePostExit, publishArchive: createPublisher(archiveRoots)});
}

module.exports = {runScience};