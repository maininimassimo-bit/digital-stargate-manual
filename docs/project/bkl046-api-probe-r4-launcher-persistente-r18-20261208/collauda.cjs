'use strict';

const assert=require('node:assert/strict');
const cp=require('node:child_process');
const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const {composePinnedLauncher}=require('./persistent_launcher.cjs');
const {loadProtectedLauncher}=require('./protected_entry.cjs');

const common='K:/DigitalStarGate/pixinsight-coordination-20261114-r1/';
const study='O:/dsg-shared-runtime-v3/calibration-api-probe-integration-20261117-r1/';
const runtime=study+'vm-dsg-shared-candidata-python-custodia-r18-20261208/';
const virtualRoot=study+'fixture-persistent-r18/';
const handoffRoot='O:/BKL046-API-probe-R4-Protocollo-Custodia-R18-20261208/';
const guardianPin='d8ebb704adc6bcfe72adfcc856b8a12231abd24bbb8de81e67c815a6fe3776df';
const adapterPin='5823caca7445efaff4475b40991f313296e6448dba28ac29b3d444e15404bea7';
const handoffPin='10cc03625aae25ef9cd02f05a64bbab128a1977308bf4cfdee37642b33503049';
const releasePin='4445af66551a9986cc6cf50af049b63519e9f2fdea2a7054b032e77e553750cd';
const subjects=[
    ['fc12570cd8699e707a83ef12629399c3','487681b0ea9e84aa4cb6ba0ad51338141cb2e3fa4068cf3e267fc9b1e32c717f'],
    ['b169697263b98e8d9e698d3d957cc1bc','fab8fa8aee64ce7054b3322bb5cc48c2b2dd3b4c028806910efdc3383e2cff91'],
];
const hash=raw=>crypto.createHash('sha256').update(raw).digest('hex');
const pin=(file,raw)=>({path:file,byteLength:raw.length,sha256:hash(raw)});
function readPinned(file,digest) {
    const raw=fs.readFileSync(file);
    assert.equal(hash(raw),digest,file);
    return raw;
}
function canonical(value) {
    if(value!==null&&typeof value==='object') {
        return '{'+Object.keys(value).sort().map(key=>JSON.stringify(key)+':'+canonical(value[key])).join(',')+'}';
    }
    return JSON.stringify(value);
}
function signed(body,keys) {
    const signature=crypto.sign(null,Buffer.from(canonical(body)),keys.privateKey).toString('base64');
    return Buffer.from(canonical({body,signature}));
}

const pyLoad=[
    'import hashlib,json,pathlib,sys',
    'def load(file,pin):',
    ' raw=pathlib.Path(file).read_bytes()',
    ' assert hashlib.sha256(raw).hexdigest()==pin',
    ' scope={"__name__":"candidate"}',
    ' exec(compile(raw,file,"exec"),scope)',
    ' return scope',
].join('\n')+'\n';
const guardian=pyLoad+[
    'file,pin,scratch,operation=sys.argv[1:]',
    'state=pathlib.Path(scratch).resolve(strict=True)',
    'assert state.name=="state" and state.parent.name.startswith("DSG-persistent-")',
    'raise SystemExit(load(file,pin)["serve"]("BKL-051",operation,state,share_launch_custody=True))',
].join('\n');
const lockProbe=pyLoad+[
    'file,pin,lock=sys.argv[1:]',
    'api=load(file,pin)["WindowsFiles"]()',
    'with api.reader(pathlib.Path(lock)) as (h,_):',
    ' device,name=api.identity(h)',
    ' print(json.dumps([str(device),name.hex()]))',
].join('\n');

async function bounded(promise,milliseconds=45000) {
    let timer;
    try {
        return await Promise.race([promise,new Promise((_,reject)=>{
            timer=setTimeout(()=>reject(Error('Fixture wait expired')),milliseconds);
        })]);
    } finally {clearTimeout(timer);}
}

async function test(sourceOperation,sourceSha) {
    const desc=JSON.parse(readPinned(runtime+'candidate-descriptor-'+sourceOperation+'.json',sourceSha));
    const operation=desc.scope.operationRef;
    const python=desc.invocation.executable;
    const folder=fs.mkdtempSync(path.join(__dirname,'DSG-persistent-'));
    assert.equal(path.dirname(fs.realpathSync(folder)),fs.realpathSync(__dirname));
    const state=path.join(folder,'state');
    fs.mkdirSync(state);
    const lockPath=path.join(state,'host.lock');
    fs.closeSync(fs.openSync(lockPath,'wx'));
    const lock=JSON.parse(cp.execFileSync(python,['-I','-S','-B','-c',lockProbe,
        handoffRoot+'release_custody.py',releasePin,lockPath],{encoding:'utf8',windowsHide:true}));

    const mount=new Map();
    const before=[...desc.rows];
    function stage(file,bytes) {
        mount.set(file,bytes);
        const row=pin(file,bytes), position=desc.rows.findIndex(item=>item.path===file);
        if(position<0) desc.rows.push(row); else desc.rows[position]=row;
        return row;
    }
    for(const [role,leaf] of [['root','probe_root_operator_r3.cjs'],['common','probe_common_owner_r3.cjs']]) {
        const file=virtualRoot+leaf;
        stage(file,fs.readFileSync(path.join(__dirname,leaf)));
        desc.modules[role]=file;
    }
    const guardianFile=stage(common+'coordinator.py',readPinned(handoffRoot+'guardian-with-handoff.py',guardianPin));
    const adapterFile=stage(common+'original-parent-adapter.cjs',readPinned(handoffRoot+'original-parent-adapter-candidate.cjs',adapterPin));
    const manifestFile=stage(common+'MANIFEST-R4.json',Buffer.from(JSON.stringify(
        [guardianFile,adapterFile].map(item=>({Path:item.path,Hash:item.sha256})))));
    // The test overlays the indexes only in memory. This is not a new common policy approval.
    const currentSource=before.find(row=>row.path===common+'CURRENT.json');
    const current=JSON.parse(readPinned(currentSource.path,currentSource.sha256));
    current.manifestSha256=manifestFile.sha256;
    current.reviewedGuardianSha256=guardianFile.sha256;
    const currentFile=stage(currentSource.path,Buffer.from(JSON.stringify(current)));
    const commonRows=[currentFile,manifestFile,guardianFile,adapterFile,
        ...['ARB-R4.md','RQ-R4.md'].map(name=>before.find(row=>row.path===common+name))];
    const handoff=stage(virtualRoot+'handoff.cjs',readPinned(handoffRoot+'handoff.cjs',handoffPin));
    const descriptorPath=virtualRoot+'descriptor-'+operation+'.json';
    const descriptorBytes=Buffer.from(JSON.stringify(desc));
    mount.set(descriptorPath,descriptorBytes);
    const descriptorPin=pin(descriptorPath,descriptorBytes);

    const arb=crypto.generateKeyPairSync('ed25519'), rq=crypto.generateKeyPairSync('ed25519');
    const publicKey=keyPair=>keyPair.publicKey.export({type:'spki',format:'der'}).toString('base64');
    const scope='FULL_API_PROBE_OPERATION';
    const reviewPolicy=Buffer.from(canonical({protocol:'DSG_CAL_API_PROBE_REVIEW_POLICY_V1',scope,
                                            arbPublic:publicKey(arb),rqPublic:publicKey(rq)}));
    const policy=Buffer.from(JSON.stringify({protocol:'DSG_BKL051_R18_PERSISTENT_POLICY_V1',machine:'DSG-SHARED',
        reviewPolicySha256:hash(reviewPolicy),coordination:{common:commonRows,handoff,lock,
            python:pin(python,readPinned(python,'c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d'))}}));
    const shared={protocol:'DSG_CAL_API_PROBE_SIGNED_REVIEW_V1',scope,decision:'APPROVED',
                  subjectSha256:descriptorPin.sha256,operationRef:operation,nativeStarted:false};
    const arbFile=virtualRoot+'arb.json',rqFile=virtualRoot+'rq.json';
    const arbBytes=signed({...shared,role:'ARB',evidenceSha256:hash(Buffer.from('fixture ARB'))},arb);
    const rqBytes=signed({...shared,role:'RQ',evidenceSha256:hash(Buffer.from('fixture RQ')),arbSha256:hash(arbBytes)},rq);
    mount.set(arbFile,arbBytes);mount.set(rqFile,rqBytes);
    const reviews={ARB:pin(arbFile,arbBytes),RQ:pin(rqFile,rqBytes)};

    const children=new Map();
    let activeReads=0;
    function spawn(role,args,settings) {
        assert(!children.has(role));
        const child=cp.spawn(python,args,settings);
        const item={child,errors:'',closed:new Promise(resolve=>child.once('close',(code,signal)=>resolve({code,signal})))};
        child.stderr?.on('data',data=>{item.errors+=data.toString()});
        children.set(role,item);
        return child;
    }
    const allowed=new Set([python,...desc.rows.map(row=>row.path)]);
    const host={
        fs:{readFileSync(file) {
            if(mount.has(file)) return mount.get(file);
            if(file===common+'state/active.json') {
                activeReads++;
                return fs.readFileSync(path.join(state,'active.json'));
            }
            assert(allowed.has(file)&&!file.includes('/state/'),file);
            return fs.readFileSync(file);
        },...Object.fromEntries(['openSync','readSync','writeSync','fstatSync','lstatSync','fsyncSync','closeSync']
            .map(name=>[name,()=>assert.fail('Unexpected publication IO: '+name)]))},
        crypto,
        require(name) {
            if(name==='node:child_process') return {spawn(executable,args,settings){
                assert.equal(executable,python);
                assert.deepEqual(args.slice(0,4),['-I','-S','-B','-c']);
                assert.equal(hash(Buffer.from(args[4])),desc.storageCode.sha256);
                return spawn('storage',args,settings);
            }};
            assert(['node:vm','node:path','node:crypto','node:fs','node:readline'].includes(name));
            return require(name);
        },
        cp:{spawn(executable,args,settings) {
            assert.equal(executable,python);
            if(args.at(-1)==='--launch-custody-v1') {
                assert.deepEqual(args.slice(5),[common+'coordinator.py',guardianPin,'--milestone','BKL-051',
                                               '--operation',operation,'--guardian','--identity-v2','--launch-custody-v1']);
                return spawn('guardian',['-I','-S','-B','-c',guardian,handoffRoot+'guardian-with-handoff.py',
                                         guardianPin,state,operation],settings);
            }
            assert.deepEqual(args,desc.invocation.argv);
            assert.deepEqual(settings.stdio,['pipe','pipe','pipe','pipe','pipe','pipe']);
            return spawn('parent',args,settings);
        }},
    };

    const build=()=>composePinnedLauncher(host,policy,hash(policy),reviewPolicy);
    try {
        assert.throws(()=>loadProtectedLauncher(host,policy,reviewPolicy),/PROTECTED_POLICY_UNATTESTED/);
        assert.equal(children.size,0);
        const unsigned=Buffer.from(canonical(shared));
        mount.set(arbFile,unsigned);
        assert.throws(()=>build().install(descriptorPin,{...reviews,ARB:pin(arbFile,unsigned)}),/F06_AUTHORITY_FIELDS/);
        mount.set(arbFile,arbBytes);
        assert.equal(children.size,0);
        // A self-consistent set of pins and signatures still needs the required CURRENT bindings.
        const badCurrent=Buffer.from(JSON.stringify({...current,manifestSha256:'0'.repeat(64)}));
        const badDesc=JSON.parse(descriptorBytes);
        const badCurrentPin=pin(currentFile.path,badCurrent);
        badDesc.rows=badDesc.rows.map(row=>row.path===currentFile.path?badCurrentPin:row);
        const badDescRaw=Buffer.from(JSON.stringify(badDesc));
        const badDescPin=pin(descriptorPath,badDescRaw);
        const badArb=signed({...shared,subjectSha256:badDescPin.sha256,role:'ARB',
            evidenceSha256:hash(Buffer.from('fixture ARB'))},arb);
        const badRq=signed({...shared,subjectSha256:badDescPin.sha256,role:'RQ',arbSha256:hash(badArb),
            evidenceSha256:hash(Buffer.from('fixture RQ'))},rq);
        const badPolicy=JSON.parse(policy);
        badPolicy.coordination.common=badPolicy.coordination.common.map(row=>row.path===currentFile.path?badCurrentPin:row);
        const badPolicyRaw=Buffer.from(JSON.stringify(badPolicy));
        try {
            mount.set(currentFile.path,badCurrent);mount.set(descriptorPath,badDescRaw);
            mount.set(arbFile,badArb);mount.set(rqFile,badRq);
            assert.throws(()=>composePinnedLauncher(host,badPolicyRaw,hash(badPolicyRaw),reviewPolicy)
                .install(badDescPin,{ARB:pin(arbFile,badArb),RQ:pin(rqFile,badRq)}),/COMMON_CURRENT_SCOPE/);
            assert.equal(children.size,0);
        } finally {
            mount.set(currentFile.path,Buffer.from(JSON.stringify(current)));mount.set(descriptorPath,descriptorBytes);
            mount.set(arbFile,arbBytes);mount.set(rqFile,rqBytes);
        }
        const drifted=build().install(descriptorPin,reviews);
        const guardianPath=common+'coordinator.py',originalGuardian=mount.get(guardianPath);
        try {
            mount.set(guardianPath,Buffer.from('fixture drift'));
            await assert.rejects(drifted.root.admitOnce(),/PIN_CHANGED/);
            assert.equal(children.size,0);
        } finally {mount.set(guardianPath,originalGuardian);}
        const launcher=build();
        const owned=launcher.install(descriptorPin,reviews);
        assert.throws(()=>launcher.install(descriptorPin,reviews),/OPERATION_ONCE/);
        assert.equal(children.size,0);
        const status=await bounded(owned.root.admitOnce());
        assert.equal(status.command,'status');
        assert.equal(status.result.state,'AWAIT_ORIGINAL_PREPARATION');
        assert.equal(status.result.prepareAttempted,false);
        assert.throws(()=>owned.bindPublication(),/ORIGINAL_PREPARE_REQUIRED_FOR_PUBLICATION/);
        assert.deepEqual([...children.keys()],['storage','guardian','parent']);
        assert.equal(owned.root.channel.child,children.get('parent').child);
        assert.equal(activeReads,1);
        assert(fs.existsSync(path.join(state,'active.json')));
        assert(!fs.readdirSync(state).some(name=>name.endsWith('-released.json')));
        return {sourceOperation,sourceSha,verifiedSignedFixtureRoles:true,unattestedEntryRejected:true,
            unsignedReviewRejected:true,inconsistentCurrentRefusedBeforeSpawn:true,changedCoordinatorRefusedBeforeSpawn:true,repeatRootRejected:true,
            publicationBeforePrepareRejected:true,actualStorageCustody:true,originalGuardianAndParentBound:true,statusFrames:1,
            productionPrepareSent:false,nativeStartSent:false,isolatedReservationRetained:true};
    } catch (error) {
        for(const item of children.values()) if(item.errors) console.error(item.errors);
        throw error;
    } finally {
        for(const [role,{child}] of [...children].reverse()) {
            if(child.exitCode!==null||child.signalCode!==null) continue;
            if(role==='parent'||role==='storage') child.kill();
            else child.stdin.end();
        }
        await bounded(Promise.all([...children.values()].map(item=>item.closed)));
        const safe=fs.realpathSync(folder);
        assert.equal(path.dirname(safe),fs.realpathSync(__dirname));
        assert(path.basename(safe).startsWith('DSG-persistent-'));
        fs.rmSync(safe,{recursive:true});
    }
}
async function main(){
    const results=[];
    for(const [op,sha] of subjects) results.push(await test(op,sha));
    console.log(JSON.stringify({schema:'BKL046_R18_PERSISTENT_LAUNCHER_NTFS_V1',results,
        fixtureDescriptorOverlay:true,reviewKeysEphemeral:true,productionPolicyInstalled:false,
        canonicalRegistryAccesses:0,nativeAdmissionRequested:false,pixInsightStarted:false},null,2));
}
main().catch(error=>{console.error(error);process.exitCode=1;});
