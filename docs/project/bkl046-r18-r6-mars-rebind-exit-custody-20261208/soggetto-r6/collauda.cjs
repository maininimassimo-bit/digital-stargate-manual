'use strict';

const assert=require('node:assert/strict');
const cp=require('node:child_process');
const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');

const commonRoot='K:/DigitalStarGate/pixinsight-coordination-20261114-r1/';
const subject=__dirname;
const commonAuthority=path.join(__dirname,'common_review_r18_r2.cjs');
const python='C:/Program Files/DSG-MARS-v12-Signer/python/python.exe';
const hash=raw=>crypto.createHash('sha256').update(raw).digest('hex');
const pin=(name,raw)=>({path:name,sha256:hash(raw),byteLength:raw.length});
function canonical(value) {
    if(Array.isArray(value))return '['+value.map(canonical).join(',')+']';
    if(value!==null&&typeof value==='object')return '{'+Object.keys(value).sort()
        .map(key=>JSON.stringify(key)+':'+canonical(value[key])).join(',')+'}';
    return JSON.stringify(value);
}
const encode=value=>Buffer.from(canonical(value));
function sign(body,pair){
    return encode({body,signature:crypto.sign(null,encode(body),pair.privateKey).toString('base64')});
}
const pub=pair=>pair.publicKey.export({type:'spki',format:'der'}).toString('base64');
function bytes(source,name){return fs.readFileSync(path.join(source,name));}
function compile(raw,filename,dependencies){
    const module={exports:{}};
    vm.runInThisContext('(function(module,require){'+raw.toString('utf8')+'\n})',{filename})
      (module,id=>{
          assert(Object.hasOwn(dependencies,id),id);
          return dependencies[id];
      });
    return module.exports;
}
function forTree(root){
    return fs.readdirSync(root,{recursive:true,withFileTypes:true}).filter(item=>item.isFile()).map(item=>
        path.relative(root,path.join(item.parentPath,item.name)).split(path.sep).join('/')).sort();
}

function commonFiles(arb,rq){
    const raw=fs.readFileSync(commonAuthority);
    assert.equal(hash(raw),'e0c4e39e839a9bc3951f1a77d451304463b272b9a916a7dcf65b9d16a655f8f6');
    const fixtureScope='DSG_PI_COMMON_COORDINATOR_R18_R6_REPLICA_ONLY';
    const commonPolicy=encode({protocol:'DSG_R4_COMMON_REVIEW_TRUST_V1',scope:fixtureScope,
                               arbPublic:pub(arb),rqPublic:pub(rq)});
    const input={subjectRaw:bytes(subject,'soggetto.json'),
        manifestRaw:bytes(subject,'MANIFEST-R4.proposto.json'),
        currentDraftRaw:bytes(subject,'CURRENT.proposto.json'),
        binaries:Object.fromEntries(['coordinator.py','original-parent-adapter.cjs','handoff.cjs']
           .map(name=>[name,bytes(path.join(subject,'comune'),name)]))};
    const subjectSha256=hash(input.subjectRaw);
    const technicalFixture={schema:'BKL046_R18_COMMON_TECHNICAL_REVIEW_V1',decision:'APPROVED_TECHNICAL',
        scope:'COMMON_COORDINATOR_CANDIDATE',subjectSha256,signedReceipt:false,productionAuthorized:false,
        note:'Simulated outcome for isolated fixture. No technical or operational review.'};
    input.technicalArbRaw=encode({...technicalFixture,role:'ARB'});
    const arbPin=hash(input.technicalArbRaw);
    input.technicalRqRaw=encode({...technicalFixture,role:'RQ',arbSha256:arbPin});
    const rqPin=hash(input.technicalRqRaw);
    const fixtureAssembler=raw.toString('utf8')
        .replace(/const SUBJECT_PIN=.*?;/, 'const SUBJECT_PIN='+JSON.stringify(subjectSha256)+';')
        .replace(/const ARB_TECHNICAL_PIN=.*?;/,'const ARB_TECHNICAL_PIN='+JSON.stringify(arbPin)+';')
        .replace(/const RQ_TECHNICAL_PIN=.*?;/,'const RQ_TECHNICAL_PIN='+JSON.stringify(rqPin)+';')
        .replace("const SCOPE='DSG_PI_COMMON_COORDINATOR_R18_R2';",'const SCOPE='+JSON.stringify(fixtureScope)+';')
        .replace('BKL046_R4_R18_COMMON_REVIEW_SUBJECT_R2','BKL046_R4_R18_COMMON_REVIEW_SUBJECT_R6');
    const exactLegacy=compile(raw,commonAuthority,{'node:crypto':crypto}).createCommonReviewAssembler;
    assert.throws(()=>exactLegacy(commonPolicy,hash(commonPolicy)),/INDEPENDENT_KEYS_AND_SCOPE/);
    const {createCommonReviewAssembler}=compile(Buffer.from(fixtureAssembler),commonAuthority,{'node:crypto':crypto});
    const body={protocol:'DSG_R4_COMMON_SIGNED_REVIEW_V1',scope:fixtureScope,decision:'APPROVED',
        subjectSha256,manifestSha256:hash(input.manifestRaw)};
    const signedArbRaw=sign({...body,role:'ARB',technicalReviewSha256:arbPin},arb);
    const signedRqRaw=sign({...body,role:'RQ',technicalReviewSha256:rqPin,
        signedArbSha256:hash(signedArbRaw)},rq);
    return createCommonReviewAssembler(commonPolicy,hash(commonPolicy))({...input,signedArbRaw,signedRqRaw});

}

const work='O:/dsg-shared-runtime-v3';
const candidate=work+'/calibration-api-probe-integration-20261117-r1/vm-dsg-shared-api-probe-r18-r6-arb-fixes-fixture-20261208';
const handoffSource=path.join(__dirname,'comune','coordinator.py');
const guardianPin='5929dd69f160edbf16f9b233c98c9cd353bb8870c117343ccd4cd7c322bec1eb';
const wrapperPin='188997d33fd1a226b6fb8f96ffe02dd3f5978326b4e16f5bf805c0a8cf606e85';
const guardianFixture=[
    'from hashlib import sha256',
    'from pathlib import Path',
    'import sys,types,json',
    'file,digest,folder,*invocation=sys.argv[1:]',
    'raw=Path(file).read_bytes()',
    'assert sha256(raw).hexdigest()==digest',
    'state=Path(folder).resolve(strict=True)',
    'assert state.name=="state" and state.parent.name.startswith("DSG-integrated-")',
    'module={"__name__":"fixture_guardian"}',
    'exec(compile(raw,file,"exec"),module)',
    'original=module["serve"]',
    'def isolated(milestone, op, **options):',
    ' assert options["archive_root"]==Path("O:/dsg-shared-r4-permanent-v3")',
    ' assert callable(options["execution_factory"])',
    ' assert milestone=="BKL-051" and op in invocation',
    ' return original(milestone,op,state,**options)',
    'module["serve"]=isolated',
    'sys.argv=[file,*invocation]',
    'raise SystemExit(module["main"]())',
].join('\n');

const lockProbe=[
    'from hashlib import sha256',
    'from pathlib import Path',
    'import json,sys',
    'file,digest,lock=sys.argv[1:]',
    'raw=Path(file).read_bytes()',
    'assert sha256(raw).hexdigest()==digest',
    'module={"__name__":"lock_probe"}',
    'exec(compile(raw,file,"exec"),module)',
    'api=module["WindowsFiles"]()',
    'with api.reader(Path(lock)) as (h,_):',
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

function setup(row,common,stage,arb,rq,resources){
    const folder=fs.mkdtempSync(path.join(work,'DSG-integrated-'));
    assert.equal(path.dirname(fs.realpathSync(folder)),fs.realpathSync(work));
    const children=new Map();
    const context={folder,children};
    resources.push(context);
    const state=path.join(folder,'state');
    fs.mkdirSync(state);
    fs.mkdirSync(path.join(folder,'native-api-probe-operations'));
    const lockPath=path.join(state,'host.lock');
    fs.closeSync(fs.openSync(lockPath,'wx'));
    const lock=JSON.parse(cp.execFileSync(python,['-I','-S','-B','-c',lockProbe,handoffSource,guardianPin,lockPath],
                                        {encoding:'utf8',windowsHide:true}));

    const mount=new Map(Object.entries(common.files).map(([name,value])=>[commonRoot+name,value]));
    const staticNames=['CURRENT.json','MANIFEST-R4.json','ARB-R4.md','RQ-R4.md','coordinator.py','original-parent-adapter.cjs'];
    const commonPins=staticNames.map(name=>pin(commonRoot+name,common.files[name]));
    const logical=candidate+'/';
    const handoff=pin(logical+'handoff.cjs',common.files['handoff.cjs']);
    const scope='FULL_API_PROBE_OPERATION';
    const reviewPolicy=encode({protocol:'DSG_CAL_API_PROBE_REVIEW_POLICY_V1',scope,arbPublic:pub(arb),rqPublic:pub(rq)});
    const policy=encode({protocol:'DSG_BKL051_R18_PERSISTENT_POLICY_V1',machine:'DSG-SHARED',
        reviewPolicySha256:hash(reviewPolicy),coordination:{common:commonPins,handoff,lock,
            python:pin(python,fs.readFileSync(python))}});

    const descriptorPath=logical+'candidate-descriptor-'+row.operation+'.json';
    const descriptorBytes=fs.readFileSync(descriptorPath);
    assert.equal(hash(descriptorBytes),row.descriptorSha256);
    const desc=JSON.parse(descriptorBytes);
    const allowed=new Set([python,descriptorPath,...desc.rows.map(item=>item.path)]);
    const signedBase={protocol:'DSG_CAL_API_PROBE_SIGNED_REVIEW_V1',scope,decision:'APPROVED',
        subjectSha256:row.descriptorSha256,operationRef:row.operation,nativeStarted:false};
    const arbRaw=sign({...signedBase,role:'ARB',evidenceSha256:hash(Buffer.from('fixture scientific ARB'))},arb);
    const rqRaw=sign({...signedBase,role:'RQ',evidenceSha256:hash(Buffer.from('fixture scientific RQ')),
        arbSha256:hash(arbRaw)},rq);
    const arbFile=logical+'fixture-arb-'+row.operation+'.json',rqFile=logical+'fixture-rq-'+row.operation+'.json';
    mount.set(arbFile,arbRaw);
    mount.set(rqFile,rqRaw);
    const reviewPins={ARB:pin(arbFile,arbRaw),RQ:pin(rqFile,rqRaw)};
    const operationRoot=path.join(folder,'native-api-probe-operations',row.operation);
    const outputRoot=work+'/native-api-probe-operations/'+row.operation;
    assert(!fs.existsSync(outputRoot));

    function spawn(role,args,settings){
        assert(!children.has(role));
        const child=cp.spawn(python,args,settings);
        const item={child,errors:'',closed:new Promise(resolve=>child.once('close',(code,signal)=>resolve({code,signal})))};
        child.stderr?.on('data',data=>{
            item.errors+=data.toString();
            if(process.env.DSG_FIXTURE_DIAGNOSTICS==='1')process.stderr.write(data);
        });
        children.set(role,item);
        return child;
    }

    let activeReads=0;
    const host={
        fs:{readFileSync(file){
            if(mount.has(file))return mount.get(file);
            if(file===commonRoot+'state/active.json'){
                activeReads++;
                return fs.readFileSync(path.join(state,'active.json'));
            }
            assert(allowed.has(file)&&!file.includes('/state/'),file);
            return fs.readFileSync(file);
        },lstatSync(file,options){
            assert.equal(file,outputRoot);
            return fs.lstatSync(operationRoot,options);
        },...Object.fromEntries(['openSync','readSync','writeSync','fstatSync','fsyncSync','closeSync']
          .map(name=>[name,()=>assert.fail('Unexpected UI publication IO: '+name)]))},
        crypto,
        require(name){
            if(name==='node:child_process')return {spawn(executable,args,settings){
                assert.equal(executable,python);
                assert.deepEqual(args.slice(0,4),['-I','-S','-B','-c']);
                assert.equal(hash(Buffer.from(args[4])),desc.storageCode.sha256);
                return spawn('storage',args,settings);
            }};
            assert(['node:vm','node:path','node:crypto','node:fs','node:readline'].includes(name));
            return require(name);
        },
        cp:{spawn(executable,args,settings){
            assert.equal(executable,python);
            if(args.at(-4)==='--job-plan-v1'){
                const contract=JSON.parse(fs.readFileSync(desc.storageContract.path));
                const archivePin=contract.pins.permanent.ancestry.at(-1)[1].slice(0,2).join(':');
                assert.deepEqual(args.slice(5),[commonRoot+'coordinator.py',guardianPin,'--milestone','BKL-051',
                                               '--operation',row.operation,'--guardian','--identity-v2','--launch-custody-v1','--archive-root-id-v1',archivePin,
                                               '--job-plan-v1',desc.plan.path,desc.plan.sha256,String(desc.plan.byteLength)]);
                return spawn('guardian',['-I','-S','-B','-c',guardianFixture,handoffSource,guardianPin,
                                         state,...args.slice(7)],settings);
            }
            assert.deepEqual(args,desc.invocation.argv);
            assert.deepEqual(settings.stdio,['pipe','pipe','pipe','pipe','pipe','pipe']);
            const wrapper=path.join(__dirname,'padre-integrazione.py');
            assert.equal(hash(fs.readFileSync(wrapper)),wrapperPin);
            return spawn('parent',['-I','-S','-B',wrapper,folder,stage,...args.slice(4)],
                         {...settings,env:{...settings.env,DSG_FIXTURE_ENTRY_SHA256:hash(args[4])}});
        }},
    };
    const persist=require(path.join(candidate,'persistent_launcher.cjs'));
    const protect=require(path.join(candidate,'protected_entry.cjs'));
    assert.throws(()=>protect.loadProtectedLauncher(host,policy,reviewPolicy),/PROTECTED_POLICY_UNATTESTED/);
    const launcher=persist.composePinnedLauncher(host,policy,hash(policy),reviewPolicy);
    const owned=launcher.install(pin(descriptorPath,descriptorBytes),reviewPins);
    assert.equal(children.size,0);

    return Object.assign(context,{owned,operationRoot,outputRoot,state,row,activeReads:()=>activeReads});
}

async function start(context){
    const {owned,children}=context;
    const status=await bounded(owned.root.admitOnce());
    assert.equal(status.command,'status');
    assert.equal(status.result.state,'AWAIT_ORIGINAL_PREPARATION');
    assert.equal(status.result.prepareAttempted,false);
    assert.deepEqual([...children.keys()],['storage','guardian','parent']);
    assert.equal(owned.root.channel.child,children.get('parent').child);
    assert.equal(context.activeReads(),1);
}

async function prepare(context,common) {
    const {owned,children,operationRoot,state,outputRoot}=context;
    let response=await owned.root.send('prepare',null,{timeoutMilliseconds:1});
    assert.equal(response.status,'WAIT_SAME_ORIGINAL_RESPONSE');
    const deadline=Date.now()+600000;
    while(response.status==='WAIT_SAME_ORIGINAL_RESPONSE'&&Date.now()<deadline){
        response=await owned.root.observeSameResponse({timeoutMilliseconds:5000});
        const errors=children.get('parent').errors;
        if(errors.includes('COMPLETE_HEADER_PARENT_RETAINED_NO_RETRY'))throw Error(errors);
    }
    assert.equal(response.command,'prepare');
    assert.equal(response.sequence,2);
    assert.equal(response.result.state,'PREPARED');
    assert.equal(response.result.startAttempted,false);
    assert.equal(response.parentExit0Eligible,false);
    assert.equal(owned.root.channel.commands.length,2);
    const index=JSON.parse(bytes(operationRoot,'external-source-index.json'));
    assert.equal(index.length,8);
    const staticNames=new Set(['coordinator.py','original-parent-adapter.cjs','MANIFEST-R4.json','ARB-R4.md','RQ-R4.md']);
    const reservation=owned.root.admission.coordinationRecord.reservation;
    const liveNames=new Set(['active.json',reservation+'-acquired.json',reservation+'-original.json']);
    function writeDenied(file) {
        assert.throws(()=>{
            const handle=fs.openSync(file,'r+');
            fs.closeSync(handle);
        },error=>['EBUSY','EACCES','EPERM'].includes(error.code));
    }
    for(const [offset,item] of index.entries()){
        const leaf=path.basename(item.path);
        if(offset<5){
            assert(staticNames.delete(leaf));
            const raw=bytes(operationRoot,'external-source-'+String(offset).padStart(4,'0')+'.bin');
            assert.deepEqual(raw,common.files[leaf]);
            assert.equal(hash(raw),item.sha256);
        } else {
            assert(liveNames.delete(leaf));
            const raw=bytes(operationRoot,'own-binding-'+leaf);
            assert.deepEqual(raw,bytes(state,leaf));
            assert.equal(hash(raw),item.sha256);
            writeDenied(path.join(state,leaf));
        }
    }
    assert.equal(staticNames.size,0);
    assert.equal(liveNames.size,0);
    const entries=fs.readdirSync(operationRoot);
    assert.equal(entries.length,78);
    assert(!entries.includes('native-effects-permit.bin'));
    assert(!entries.some(name=>name.startsWith('.effects-permit-')));
    const entry=bytes(operationRoot,'entry.js').toString('utf8');
    assert.equal((entry.match(/CAL_API_EFFECTS_PERMIT_PIN/g)||[]).length,1);
    assert(entry.indexOf('CAL_API_EFFECTS_PERMIT_PIN')<entry.indexOf('var DSGCalibrationApiProbeOwnedIO;')||
           entry.indexOf('CAL_API_EFFECTS_PERMIT_PIN')<entry.lastIndexOf('var result=DSGCalibrationApiProbeOwner'));
    assert.match(entry, /"leaf":"native-effects-permit\.bin","deadline":[0-9]+,"wait":30,"sha256":"[0-9a-f]{64}"/);
    writeDenied(path.join(operationRoot,'entry.js'));
    assert(fs.existsSync(path.join(state,'active.json')));
    assert(!fs.existsSync(path.join(state,reservation+'-released.json')));
    assert(!fs.existsSync(outputRoot));
    const publisher=owned.bindPublication();
    assert.equal(publisher.operator,owned.root);
    assert.throws(()=>owned.bindPublication(),/ORIGINAL_PREPARE_REQUIRED_FOR_PUBLICATION/);
    return {preparedFiles:78,commonSourcesExact:5,reservationRecordsExact:3,renderedEffectsGuard:true,permitAbsentDuringPrepare:true,
        writeConflicts:4,publicationBoundAfterPrepare:true,originalPendingObservedWithoutResend:true,
        isolatedReservationHeld:true,nativeStartSent:false};
}

async function witnessStart(context){
    const {owned,children,operationRoot,state}=context;
    async function send(command){
        let response=await owned.root.send(command,null,{timeoutMilliseconds:100});
        const limit=Date.now()+180000;
        while(response.status==='WAIT_SAME_ORIGINAL_RESPONSE'&&Date.now()<limit){
            response=await owned.root.observeSameResponse({timeoutMilliseconds:5000});
            const errors=children.get('parent').errors;
            if(errors.includes('COMPLETE_HEADER_PARENT_RETAINED_NO_RETRY'))throw Error(errors);
        }
        assert.equal(response.command,command);
        return response.result;
    }
    const started=await send('start');
    assert.equal(started.state,'RUNNING');
    assert.equal(started.startAttempted,true);
    const ready=path.join(operationRoot,'witness-ready.json');
    const limit=Date.now()+20000;
    let marker;
    while(marker===undefined){
        try{marker=JSON.parse(fs.readFileSync(ready,'utf8'));}
        catch(err){
            if(err.code!=='ENOENT'&&!(err instanceof SyntaxError))throw err;
            assert(Date.now()<limit,'Missing witness readiness');
            await new Promise(resolve=>setTimeout(resolve,30));
        }
    }
    assert.equal(hash(bytes(operationRoot,'native-effects-permit.bin')),marker.permitSha256);
    const running=await send('observe');
    assert.equal(running.state,'ORIGINAL_HANDLE_RUNNING');
    assert.equal(running.identity.nativeProcessId,String(marker.pid));
    fs.writeFileSync(path.join(operationRoot,'stop-witness'),'',{flag:'wx'});
    const until=Date.now()+20000;
    let exited=await send('observe');
    while(exited.state==='ORIGINAL_HANDLE_RUNNING'&&Date.now()<until)
        exited=await send('observe');
    assert.equal(exited.state,'ORIGINAL_HANDLE_EXIT_OBSERVED');
    assert.equal(exited.identityTrusted,true);
    assert.deepEqual(exited.identity,running.identity);
    assert.equal(exited.exitCode,0);
    const reservation=owned.root.admission.coordinationRecord.reservation;
    assert(fs.existsSync(path.join(state,'active.json')));
    assert(!fs.existsSync(path.join(state,reservation+'-released.json')));
    return {startSent:true,witnessOnly:true,permitVerifiedByWitness:true,originalHandleConsistent:true,
            originalExitCode:0,reservationRetained:true,releaseSent:false};
}

async function cleanup(resources,createCandidate){
    for(const {children} of resources){
        for(const [role,{child}] of [...children].reverse()){
            if(child.exitCode!==null||child.signalCode!==null)continue;
            if(role==='parent'||role==='storage')child.kill();
            else child.stdin.end();
        }
    }
    await bounded(Promise.all(resources.flatMap(item=>item.children?[...item.children.values()].map(child=>child.closed):[])));
    for(const item of resources){
        const safe=fs.realpathSync(item.folder);
        assert.equal(path.dirname(safe),fs.realpathSync(work));
        assert(path.basename(safe).startsWith('DSG-integrated-'));
        fs.rmSync(safe,{recursive:true});
    }
    if(createCandidate){
        const safe=fs.realpathSync(candidate);
        assert.equal(safe.toLowerCase(),path.resolve(candidate).toLowerCase());
        assert.equal(path.basename(safe),'vm-dsg-shared-api-probe-r18-r6-arb-fixes-fixture-20261208');
        fs.rmSync(safe,{recursive:true});
    }
}

async function main(){
    assert(!fs.existsSync(candidate));
    const resources=[];
    let createdCandidate=false;
    const commonRootFixture=fs.mkdtempSync(path.join(work,'DSG-integrated-'));
    resources.push({folder:commonRootFixture,children:new Map()});
    const stage=path.join(commonRootFixture,'common-source');
    fs.mkdirSync(stage);
    const arb=crypto.generateKeyPairSync('ed25519'),rq=crypto.generateKeyPairSync('ed25519');
    const common=commonFiles(arb,rq);
    for(const [name,raw] of Object.entries(common.files))fs.writeFileSync(path.join(stage,name),raw,{flag:'wx'});
    try {
        const compiler=path.join(__dirname,'congela.py');
        assert.equal(hash(fs.readFileSync(compiler)),'393e4cfb196c247c6c7ece52d3366fb7d065df67703dd91ce2b31583605c3101');
        const result=cp.spawnSync(python,['-I','-S','-B',compiler,stage,candidate],{encoding:'utf8'});
        createdCandidate=fs.existsSync(candidate);
        assert.equal(result.status,0,result.stderr);
        const frozen=JSON.parse(result.stdout);
        assert.equal(frozen.descriptorRows,78);
        const instances=[];
        const selected=process.argv[2]===undefined?frozen.descriptors:[frozen.descriptors[Number(process.argv[2])]];
        assert(selected.every(Boolean));
        for(const row of selected) {
            const context=setup(row,common,stage,arb,rq,resources);
            await start(context);
            instances.push(context);
        }
        const outcomes=await Promise.allSettled(instances.map(async context=>({prepare:await prepare(context,common),start:await witnessStart(context)})));
        const results=outcomes.map(outcome=>{
            if(outcome.status==='rejected')throw outcome.reason;
            return outcome.value;
        });
        console.log(JSON.stringify({schema:'BKL046_R18_R6_REAL_CLI_JOB_BOOTSTRAP_WITNESS_START_V1',results,frozenFiles:frozen.files,
            descriptorRows:frozen.descriptorRows,pythonModules:frozen.pythonModules,productionPolicyInstalled:false,
            ephemeralCommonAndScientificReviews:true,archiveModeSelected:true,jobBudgetHandoffV2:true,guardianJobFactoryFromActualCli:true,canonicalRegistryAccesses:0,nativeAdmissionRequested:false,pixInsightStarted:false},null,2));
    } catch(error) {
        for(const item of resources) for(const child of item.children.values()) if(child.errors) console.error(child.errors);
        throw error;
    } finally {await cleanup(resources,createdCandidate);}
}

main().catch(error=>{console.error(error);process.exitCode=1;});
