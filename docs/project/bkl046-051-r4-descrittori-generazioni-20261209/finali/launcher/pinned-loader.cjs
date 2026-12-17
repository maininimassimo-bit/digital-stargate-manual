'use strict';

const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const crypto = require('node:crypto');
const hash = raw => crypto.createHash('sha256').update(raw).digest('hex');
const hex = /^[a-f0-9]{64}$/;
const modules = ['authority.cjs','binding-comune.cjs','console-review-gate.cjs','coordinator-binding.cjs','deployment-binding.cjs',
    'graphical-evidence.cjs','graphical.cjs','handoff.cjs','launcher.cjs','lifecycle.cjs','operator-sequence.cjs',
    'operator-session.cjs','pinned-loader.cjs','original-authority.cjs','original-parent-transport.cjs','retained-index.cjs','supervisor-binding.cjs','native-supervisor.cjs','window-runner.cjs','window.ps1','read-console.ps1','run-entry.cjs','preflight-runtime.cjs'];
const bootFields = ['bootstrapManifestSha256','bootstrapEntrySha256','bootstrapSourceSha256',
    'loaderSha256','sourcesManifestSha256','expectedPythonVersion','pythonExecutable','pythonExecutableSha256'];
const builtins = new Set(['node:fs','node:path','node:vm','node:crypto','node:child_process','node:readline']);
const canonical = value => '{'+Object.keys(value).sort()
    .map(key=>JSON.stringify(key)+':'+(typeof value[key] === 'string'
        ? JSON.stringify(value[key]) : canonical(value[key]))).join(',')+'}';

function verifyPackage({directory, manifestSha256, bootstrapBinding, expectedSubjectSha256}) {
    if (!path.isAbsolute(directory) || !hex.test(manifestSha256) || !hex.test(expectedSubjectSha256) ||
        !bootstrapBinding || Object.keys(bootstrapBinding).sort().join() !== [...bootFields].sort().join() ||
        !bootFields.every(name=>typeof bootstrapBinding[name]==='string' && bootstrapBinding[name].length &&
            (!name.endsWith('Sha256') || hex.test(bootstrapBinding[name]))))
        throw Error('F06_PACKAGE_CONFIGURATION');
    const binding = Object.freeze({...bootstrapBinding});
    const manifestRaw = fs.readFileSync(path.join(directory,'launcher-manifest.json'));
    if (hash(manifestRaw)!==manifestSha256) throw Error('F06_PACKAGE_MANIFEST_PIN');
    const manifest = JSON.parse(manifestRaw);
    if (!Buffer.from(canonical(manifest)).equals(manifestRaw) ||
        Object.keys(manifest).sort().join()!==[...modules].sort().join() ||
        !modules.every(name=>typeof manifest[name]==='string' && hex.test(manifest[name])))
        throw Error('F06_PACKAGE_MANIFEST');
    const subjectSha256 = hash(canonical({protocol:'DSG_BKL051_F06_REVIEW_SUBJECT_V2',
        bootstrapBinding:binding,launcherMembersSha256:manifest}));
    if (subjectSha256!==expectedSubjectSha256) throw Error('F06_PACKAGE_SUBJECT');

    const sources = new Map();
    for (const name of modules) {
        const file = path.join(directory,name);
        const info = fs.lstatSync(file);
        if (!info.isFile() || info.nlink!==1 || info.size<1 || info.size>1048576)
            throw Error('F06_PACKAGE_FILE:'+name);
        const raw=fs.readFileSync(file);
        if (hash(raw)!==manifest[name]) throw Error('F06_PACKAGE_MEMBER:'+name);
        sources.set(name,raw);
    }
    const cache=new Map();
    function load(name) {
        if (!sources.has(name)) throw Error('F06_PACKAGE_IMPORT:'+name);
        if (cache.has(name)) return cache.get(name).exports;
        const module={exports:{}};
        cache.set(name,module);
        const proxyInspection = Object.freeze({types:Object.freeze({isProxy:require('node:util').types.isProxy})});
        const localRequire = id => name === 'console-review-gate.cjs' && id === 'node:util' ? proxyInspection :
            id.startsWith('./') ? load(id.slice(2)) :
            builtins.has(id) ? require(id) : (()=>{throw Error('F06_PACKAGE_IMPORT:'+id);})();
        try {
            vm.compileFunction(sources.get(name).toString('utf8'),['module','exports','require'],
                {filename:path.join(directory,name)})(module,module.exports,localRequire);
        } catch (error) {
            cache.delete(name);
            throw error;
        }
        return module.exports;
    }
    function configure(input) {
        const d=input.deployment;
        if (d.subjectSha256!==subjectSha256 ||
            d.python!==binding.pythonExecutable ||
            d.pythonSha256!==binding.pythonExecutableSha256 ||
            d.bootstrapSha256!==binding.bootstrapSourceSha256 ||
            d.manifestSha256!==binding.bootstrapManifestSha256 ||
            d.bootstrapEntrySha256!==binding.bootstrapEntrySha256||d.loaderSha256!==binding.loaderSha256)
            throw Error('F06_PACKAGE_LAUNCH_BINDING');
        if (Object.keys(d.window??{}).join() !== "session" || !Number.isSafeInteger(d.window.session))
            throw Error('F06_PACKAGE_WINDOW_CONFIGURATION');
        const window = Object.freeze({script:path.join(directory,'window.ps1'),
            consoleScript:path.join(directory,'read-console.ps1'),
            session:d.window.session});
        return load('launcher.cjs').configure({...input,deployment:{...d,window}});
    }
    function run(record) {
        return load('run-entry.cjs').runReviewed({record,binding,subjectSha256,configure,
            notify(event) {console.log(JSON.stringify(event));}});
    }
    return Object.freeze({subjectSha256,moduleCount:sources.size,configure,run});
}
module.exports={verifyPackage};
