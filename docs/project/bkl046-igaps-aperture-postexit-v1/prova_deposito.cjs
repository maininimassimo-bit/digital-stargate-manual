'use strict';
const assert = require('node:assert/strict');
const {createHash} = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const {createPublisher} = require('./publish_archive.cjs');

const [lab,physical,hosted] = process.argv.slice(2);
const numeric = JSON.parse(fs.readFileSync(path.join(lab,'riepilogo.json')));
const {requestId,reservation} = numeric;
const zip = path.join(lab,'aperture-results.zip');
const makeRoot = (role, folder) => ({role,path:folder,resolved:fs.realpathSync.native(folder)});
const publish = createPublisher([makeRoot('H_PHYSICAL',physical),makeRoot('K_HOSTED_VM',hosted)]);
const payload = {ticket:{requestId,reservation,ticketSha256:createHash('sha256').update('offline-fixture').digest('hex')},
  grant:{requestId,reservation},terminal:{requestId,reservation,numeric,archivePath:zip}};
const receipt = publish(payload);
assert.deepEqual(publish(payload),receipt);
assert.equal(receipt.releaseAuthorized,false);
assert.throws(()=>publish({...payload,terminal:{...payload.terminal,numeric:{...numeric,verifiedCases:561}}}),
  /IGAPS_ARCHIVE_BINDING/);
fs.writeFileSync(path.join(lab,'deposito.json'),JSON.stringify(receipt),{flag:'wx'});
