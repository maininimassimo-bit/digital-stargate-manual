'use strict';

const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const names = ['binding-comune.cjs','coordinator_authority.cjs'];
const native = new Map([['node:crypto',crypto],['node:path',path],['node:vm',vm]]);
const sha = data => crypto.createHash('sha256').update(data).digest('hex');
const isSha = value => typeof value === 'string' && /^[a-f0-9]{64}$/.test(value);

function bootstrap(directory, anchor) {
    if (!path.isAbsolute(directory) || !anchor || !isSha(anchor.manifestSha256))
        throw Error('R11_BOOTSTRAP_ANCHOR');
    // Pass the expected manifest fingerprint from the authenticated deployment.
    // The signed common manifest is orthogonal and cannot supply this anchor.
    function readPinned(name, pin) {
        const file = path.join(directory,name);
        const info = fs.lstatSync(file);
        if (!info.isFile() || info.nlink !== 1 || info.size < 1 || info.size > 1_048_576)
            throw Error('R11_BOOTSTRAP_FILE:'+name);
        const bytes = fs.readFileSync(file);
        if (sha(bytes) !== pin) throw Error('R11_BOOTSTRAP_PIN:'+name);
        return bytes;
    }
    const manifestRaw = readPinned('r11-bootstrap-manifest.json',anchor.manifestSha256);
    const manifest = JSON.parse(manifestRaw);
    if (!manifest || Object.keys(manifest).sort().join(',') !== names.join(',') ||
        !names.every(name=>isSha(manifest[name]))) throw Error('R11_BOOTSTRAP_MANIFEST');
    const exact = new Map(names.map(name=>[name,readPinned(name,manifest[name])]));
    const exports = new Map();
    function load(name) {
        if(exports.has(name)) return exports.get(name);
        const module = {exports:{}};
        vm.compileFunction(exact.get(name).toString('utf8'),['module','exports','require'],
            {filename:path.join(directory,name)})(module,module.exports,id=>{
                if(native.has(id)) return native.get(id);
                if(name==='coordinator_authority.cjs' && id==='./binding-comune.cjs') return load('binding-comune.cjs');
                throw Error('R11_BOOTSTRAP_IMPORT:'+id);
            });
        exports.set(name,module.exports);
        return module.exports;
    }
    return Object.freeze(load('coordinator_authority.cjs'));
}

module.exports={bootstrap};
