'use strict';
const fs = require('node:fs');
const path = require('node:path');
const {createHash} = require('node:crypto');
const {verify, bytes} = require('./verifica.cjs');
const installed = 'C:/ProgramData/DSG-DECam-V4/public';
const trust = 'fb77a6a007f3f49f12832c0d36aec1c01fc5c2e852b8373f0cddb59a4b313906';
const originals = {
    arb: '81d29542aa5fb28af6dc2d91494779ea31ed0e511b688fca3d9f9378a4453fd0',
    rq: '646a9df24c34b13a86f833479f9eb4fa9e8f5b37edfc7efda728772332f2143b',
    deployment: '1b413208e43f239761cc40a40ce7959461666613a6b2010e2cf4fa275eb4e774',
    operator: '29dfb47a9bf44af1fa57b5821888203a1b63470982e4b9abe0f3e1b3be7aa454',
    observer: '2b7aef36dbe84e093c976f91c7d01e5a767455fc634a1f6580c79e82a7c0eea0',
};
const hash = data => createHash('sha256').update(data).digest('hex');
const canonicalPath = value => path.resolve(value).toLowerCase();

function prepare() {
    const records = {};
    for (const [role, pin] of Object.entries(originals)) {
        const file = path.join(installed, role, 'key.json');
        const info = fs.lstatSync(file);
        if (!info.isFile() || info.isSymbolicLink() || info.nlink !== 1 || info.size > 2048 ||
            canonicalPath(fs.realpathSync.native(file)) !== canonicalPath(file)) {
            throw Error('DECAM_PUBLIC_PROOF_SOURCE');
        }
        const raw = fs.readFileSync(file);
        if (hash(raw) !== pin) throw Error('DECAM_PUBLIC_PROOF_SOURCE_PIN');
        records[role] = JSON.parse(raw);
        if (!raw.equals(bytes(records[role]))) throw Error('DECAM_PUBLIC_PROOF_SOURCE_FORMAT');
    }
    const bundle = bytes(records);
    verify(bundle, trust);
    return bundle;
}

if (require.main === module) {
    if (process.argv.length !== 2) throw Error('DECAM_PUBLIC_PROOF_ARGUMENTS');
    const bundle = prepare();
    const output = path.join(__dirname, 'prove-pubbliche.json');
    if (fs.existsSync(output)) {
        if (!fs.readFileSync(output).equals(bundle)) throw Error('DECAM_PUBLIC_PROOF_EXISTING_OUTPUT');
    } else {
        fs.writeFileSync(output, bundle, {flag: 'wx', flush: true});
    }
    console.log(JSON.stringify({proofs: 5, trustSha256: trust, bundleSha256: hash(bundle)}));
}
module.exports = {prepare, trust};
