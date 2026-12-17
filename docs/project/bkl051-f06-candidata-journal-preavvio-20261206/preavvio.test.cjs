'use strict';

const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');
const crypto=require('node:crypto');
const {test}=require('node:test');
const directory=path.join(__dirname,'launcher');
const hash=raw=>crypto.createHash('sha256').update(raw).digest('hex');
const original='3a8e3c275a9f63f0fbcda3f1952e90a6b3ccdd52ff916818edb814b871970fd3';
const candidate='c567f013c18aac2f4cafff8ac0d836fb79631cd4b87820f6fcad637d045b4ba4';

test('the frozen loader validates new bytes and refuses the historical subject',()=>{
    const subjectRaw=fs.readFileSync(path.join(__dirname,'review-subject.json'));
    const manifestRaw=fs.readFileSync(path.join(directory,'launcher-manifest.json'));
    assert.equal(hash(subjectRaw),candidate);
    const {bootstrapBinding}=JSON.parse(subjectRaw);
    const input={directory,manifestSha256:hash(manifestRaw),bootstrapBinding};
    const loader=require(path.join(directory,'pinned-loader.cjs'));
    assert.equal(loader.verifyPackage({...input,expectedSubjectSha256:candidate}).moduleCount,24);
    assert.throws(()=>loader.verifyPackage({...input,expectedSubjectSha256:original}),/F06_PACKAGE_SUBJECT/);
});

function eraseOwn(work) {
    assert.equal(path.dirname(fs.realpathSync(work)),fs.realpathSync(__dirname));
    for(const dir of [path.join(work,'ledger'),work]) {
        for(const leaf of fs.readdirSync(dir)) {
            const file=path.join(dir,leaf);
            const stat=fs.lstatSync(file);
            if(stat.isDirectory()&&dir===work&&leaf==='ledger') continue;
            assert(stat.isFile()&&!stat.isSymbolicLink());
            fs.unlinkSync(file);
        }
        fs.rmdirSync(dir);
    }
}

async function fixture(scenario,verify) {
    const work=fs.mkdtempSync(path.join(__dirname,'fixture-entry-'));
    const ledger=path.join(work,'ledger');
    fs.mkdirSync(ledger);
    let fakeAdmissions=0, spawnAttempts=0;
    const boundary=path.join(work,'parent-stderr.bin');
    try {
        const fixtureFile=(name,raw)=>{
            const file=path.join(work,name);
            fs.writeFileSync(file,raw,{flag:'wx'});
            return [file,hash(raw)];
        };
        const [bootstrap,bootstrapSha256]=fixtureFile('example-bootstrap','laboratory only');
        const [loaderPath,loaderSha256]=fixtureFile('example-loader','laboratory only');
        const [planPath,planSha256]=fixtureFile('example-plan','{}');
        const [approvalPath,approvalSha256]=fixtureFile('example-approval','{}');
        const [python,pythonSha256]=fixtureFile('example-runtime','laboratory only');
        const loader='test entry';
        const bootstrapEntrySha256=hash(loader);
        const [manifest,manifestSha256]=fixtureFile('example-manifest',JSON.stringify({
            protocol:'DSG_NATIVE_BOOTSTRAP_MANIFEST_V1',entrySha256:bootstrapEntrySha256,
            loaderSha256,bootstrapSha256,pythonExecutable:python,pythonExecutableSha256:pythonSha256,loaderPath,
        }));
        const noOp=()=>{};
        const mocks={
            'node:child_process':{spawn(){spawnAttempts++;throw Error('FIXTURE_CHILD_START_BLOCKED');}},
            './coordinator-binding.cjs':{
                verifyInstalled:noOp,authorityGrant:noOp,assertLive:noOp,
                async start(_ctx, factory){
                    fakeAdmissions++;
                    if(scenario==='appearsBeforeSpawn') fs.writeFileSync(boundary,'late bytes',{flag:'wx'});
                    return factory();
                },
            },
            './authority.cjs':{
                readTrust:()=>({supervisorPublic:'fixture'}),
                makeAuthorityVerifier:()=>scope=>({...scope,expiresAtMs:Date.now()+10000,authorized:true}),
            },
            './deployment-binding.cjs':{readBoundPolicy:()=>({path:ledger}),assertLedger:noOp},
            './graphical-evidence.cjs':{makeGraphicalEvidenceWriter:()=>({custodyManifest:noOp})},
            './supervisor-binding.cjs':{bindSupervisor:()=>({verifyConsole:noOp,observeNormalClose:noOp})},
            './native-supervisor.cjs':{makeNativeSupervisor:()=>({})},
            './custodia.cjs':{holdEvidence:noOp},
            './retained-index.cjs':{makeRetainedReader:noOp},
        };
        const raw=fs.readFileSync(path.join(directory,'launcher.cjs'),'utf8');
        const scope={exports:{}};
        vm.compileFunction(raw,['module','exports','require'])(scope,scope.exports,id=>{
            if(Object.hasOwn(mocks,id)) return mocks[id];
            if(id.startsWith('./')) return require(path.join(directory,id.slice(2)));
            assert(['node:fs','node:path','node:crypto'].includes(id));
            return require(id);
        });
        const authorityBytes=Object.fromEntries(['trust','arb','rq','owner','verifier'].map(n=>[n,Buffer.from('test '+n)]));
        const deployment={python,pythonSha256,nodeSha256:hash(fs.readFileSync(process.execPath)),
            loader,bootstrapEntrySha256,loaderSha256,bootstrap,bootstrapSha256,manifest,manifestSha256,
            prepare:{command:'PREPARE',budgetSeconds:100,planPath,planSha256,approvalPath,approvalSha256},
            subjectSha256:candidate,trustSha256:hash(authorityBytes.trust),execution:work,grantLedger:ledger,
            nativeDiagnostic:path.join(work,'diagnostic.json'),
            window:{script:planPath,consoleScript:planPath,custodyScript:planPath,session:2}};
        if(scenario==='existing') fs.writeFileSync(boundary,'old bytes',{flag:'wx'});
        const life=scope.exports.configure({deployment,authorityBytes});
        life.start();
        const expected=scenario==='clean' ? /FIXTURE_CHILD_START_BLOCKED/ : /TRANSPORT_JOURNAL_ALREADY_EXISTS:parent-stderr.bin/;
        await assert.rejects(life.wait(),expected);
        assert.equal(life.status().phase,'STOPPED_NO_RETRY');
        verify({receipts:fs.readdirSync(ledger).length,fakeAdmissions,spawnAttempts,
                originalBytes:fs.existsSync(boundary)?fs.readFileSync(boundary,'utf8'):null});
    } finally { eraseOwn(work); }
}

test('existing journal stops before ledger consumption or coordinator request',()=>fixture('existing',result=>{
    assert.deepEqual(result,{receipts:0,fakeAdmissions:0,spawnAttempts:0,originalBytes:'old bytes'});
}));

test('journal appearing after the gate stub prevents parent launch and keeps the consumed receipt',()=>fixture('appearsBeforeSpawn',result=>{
    assert.deepEqual(result,{receipts:1,fakeAdmissions:1,spawnAttempts:0,originalBytes:'late bytes'});
}));

test('clean execution preserves the normal path up to the isolated spawn boundary',()=>fixture('clean',result=>{
    assert.deepEqual(result,{receipts:1,fakeAdmissions:1,spawnAttempts:1,originalBytes:null});
}));
