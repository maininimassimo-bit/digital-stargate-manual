'use strict';

const assert=require('node:assert/strict');
const cp=require('node:child_process');
const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');

const commonRoot='K:/DigitalStarGate/pixinsight-coordination-20261114-r1/';
const subject='O:/BKL046-API-probe-R4-Soggetto-Comune-R18-R2-20261208';
const technical='O:/BKL046-API-probe-R4-Revisioni-Comune-R18-R2-20261208';
const commonAuthority='O:/BKL046-API-probe-R4-Autorita-Comune-R18-R2-20261208/common_review.cjs';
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
    const {createCommonReviewAssembler}=compile(raw,commonAuthority,{'node:crypto':crypto});
    const scope='DSG_PI_COMMON_COORDINATOR_R18_R2';
    const commonPolicy=encode({protocol:'DSG_R4_COMMON_REVIEW_TRUST_V1',scope,arbPublic:pub(arb),rqPublic:pub(rq)});
    const input={subjectRaw:bytes(subject,'soggetto.json'),manifestRaw:bytes(subject,'MANIFEST-R4.proposto.json'),
        currentDraftRaw:bytes(subject,'CURRENT.proposto.json'),technicalArbRaw:bytes(technical,'ARB-tecnica-r2.json'),
        technicalRqRaw:bytes(technical,'RQ-tecnica-r2.json'),
        binaries:Object.fromEntries(['coordinator.py','original-parent-adapter.cjs','handoff.cjs']
           .map(name=>[name,bytes(subject,name)]))};
    const body={protocol:'DSG_R4_COMMON_SIGNED_REVIEW_V1',scope,decision:'APPROVED',
        subjectSha256:hash(input.subjectRaw),manifestSha256:hash(input.manifestRaw)};
    const signedArbRaw=sign({...body,role:'ARB',technicalReviewSha256:hash(input.technicalArbRaw)},arb);
    const signedRqRaw=sign({...body,role:'RQ',technicalReviewSha256:hash(input.technicalRqRaw),
        signedArbSha256:hash(signedArbRaw)},rq);
    return createCommonReviewAssembler(commonPolicy,hash(commonPolicy))({...input,signedArbRaw,signedRqRaw});
}

const work='O:/dsg-shared-runtime-v3';
const candidate=work+'/calibration-api-probe-integration-20261117-r1/vm-dsg-shared-api-probe-r18-r2-permesso-consolidato-20261208';
const handoffSource='O:/BKL046-API-probe-R4-Soggetto-Comune-R18-R2-20261208/coordinator.py';
const guardianPin='d8ebb704adc6bcfe72adfcc856b8a12231abd24bbb8de81e67c815a6fe3776df';
const wrapperPin='4855a06bc0e23f24bf613319442db6c3427709d82d203f0b823eba6d308c591e';
const guardianFixture=[
    'from hashlib import sha256',
    'from pathlib import Path',
    'import sys',
    'file,digest,folder,operation=sys.argv[1:]',
    'raw=Path(file).read_bytes()',
    'assert sha256(raw).hexdigest()==digest',
    'state=Path(folder).resolve(strict=True)',
    'assert state.name=="state" and state.parent.name.startswith("DSG-integrated-")',
    'module={"__name__":"fixture_guardian"}',
    'exec(compile(raw,file,"exec"),module)',
    'raise SystemExit(module["serve"]("BKL-051",operation,state,share_launch_custody=True))',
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

function setup(row,common,stage,arb,rq,resources,loseCustodian){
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
            if(args.at(-1)==='--launch-custody-v1'){
                assert.deepEqual(args.slice(5),[commonRoot+'coordinator.py',guardianPin,'--milestone','BKL-051',
                                               '--operation',row.operation,'--guardian','--identity-v2','--launch-custody-v1']);
                return spawn('guardian',['-I','-S','-B','-c',guardianFixture,handoffSource,guardianPin,
                                         state,row.operation],settings);
            }
            assert.deepEqual(args,desc.invocation.argv);
            assert.deepEqual(settings.stdio,['pipe','pipe','pipe','pipe','pipe','pipe']);
            const wrapper=path.join(__dirname,'padre-integrazione.py');
            assert.equal(hash(fs.readFileSync(wrapper)),wrapperPin);
            return spawn('parent',['-I','-S','-B',wrapper,folder,stage,...args.slice(4)],
                         {...settings,env:{...settings.env,DSG_FIXTURE_ENTRY_SHA256:hash(args[4]),DSG_FIXTURE_NODE:process.execPath,DSG_FIXTURE_LOSE_CUSTODIAN:loseCustodian?"1":"0"}});
        }},
    };
    const persist=require(path.join(candidate,'persistent_launcher.cjs'));
    const protect=require(path.join(candidate,'protected_entry.cjs'));
    assert.throws(()=>protect.loadProtectedLauncher(host,policy,reviewPolicy),/PROTECTED_POLICY_UNATTESTED/);
    const launcher=persist.composePinnedLauncher(host,policy,hash(policy),reviewPolicy);
    const owned=launcher.install(pin(descriptorPath,descriptorBytes),reviewPins);
    assert.equal(children.size,0);

    return Object.assign(context,{owned,operationRoot,outputRoot,state,row,loseCustodian,activeReads:()=>activeReads});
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

async function exerciseStart(context) {
    const {owned,children,operationRoot,folder,state}=context;
    let response=await owned.root.send('start',null,{timeoutMilliseconds:1});
    const deadline=Date.now()+360000;
    while(response.status==='WAIT_SAME_ORIGINAL_RESPONSE'&&Date.now()<deadline){
        response=await owned.root.observeSameResponse({timeoutMilliseconds:5000});
        const errors=children.get('parent').errors;
        if(errors.includes('COMPLETE_HEADER_PARENT_RETAINED_NO_RETRY'))throw Error(errors);
    }
    assert.equal(response.command,'start');
    assert.equal(response.sequence,3);
    assert.equal(response.result.state,'RUNNING');
    assert.equal(response.parentExit0Eligible,false);
    const proof=path.join(folder,'witness-proof.json');
    while(!fs.existsSync(proof)&&Date.now()<deadline){
        await new Promise(resolve=>setTimeout(resolve,25));
    }
    const observed=JSON.parse(fs.readFileSync(proof));
    assert.equal(observed.observed,1);
    assert.equal(observed.failure,null);
    assert(Number.isSafeInteger(observed.pid)&&observed.pid!==children.get('parent').child.pid);
    const permit=bytes(operationRoot,'native-effects-permit.bin');
    assert.equal(permit.length,32);
    const entry=bytes(operationRoot,'entry.js');
    assert.match(entry.toString('utf8'),new RegExp('"sha256":"'+hash(permit)+'"'));
    assert.equal(owned.root.channel.commands.length,3);
    assert(fs.existsSync(path.join(state,'active.json')));
    assert(!fs.readdirSync(state).some(name=>name.endsWith('-released.json')));
    fs.writeFileSync(path.join(folder,'witness-stop'),'STOP',{flag:'wx'});

    const childDone=path.join(folder,'witness-done');
    while(!fs.existsSync(childDone)&&Date.now()<deadline){
        await new Promise(resolve=>setTimeout(resolve,25));
    }
    assert(fs.existsSync(childDone));
    return {originalParentReachedRunning:true,permitReadFromExactOriginalEntry:true,
            benignWitnessInvocations:observed.observed,onlyOneStartCommand:true,
            reservationHeld:true,releaseReceiptAbsent:true};
}

async function exerciseFault(context) {
    const {owned,children,operationRoot,folder,state}=context;
    const guardian=children.get('guardian'), parent=children.get('parent');
    const reservation=owned.root.admission.coordinationRecord.reservation;
    const names=['active.json',reservation+'-acquired.json',reservation+'-original.json'];
    const originals=names.map(leaf=>bytes(state,leaf));
    const deadline=Date.now()+360000;
    async function readMeasured(name) {
        const file=path.join(folder,name);
        while ((!fs.existsSync(file)||fs.statSync(file).size===0)&&Date.now()<deadline) {
            assert.equal(parent.child.exitCode,null,parent.errors);
            await new Promise(resolve=>setTimeout(resolve,30));
        }
        assert(fs.existsSync(file),parent.errors || name);
        return fs.readFileSync(file,'utf8');
    }
    const waiting=owned.root.send('start',null,{timeoutMilliseconds:1}).then(value=>({value}),error=>({error}));
    const leaf=await readMeasured('stage-hold.json');
    assert.match(leaf,/^\.effects-permit-[0-9a-f]{32}\.pending$/);
    assert.throws(()=>fs.closeSync(fs.openSync(path.join(operationRoot,leaf),'r')),
        error=>['EBUSY','EACCES','EPERM'].includes(error.code));
    assert(!fs.existsSync(path.join(operationRoot,'native-effects-permit.bin')));
    assert.equal(owned.root.channel.commands.length,3);
    assert.equal(guardian.child.kill(),true);
    await bounded(guardian.closed);
    fs.writeFileSync(path.join(folder,'continue-publication'),'CONTINUE',{flag:'wx'});
    assert.equal(await readMeasured('stage-refusal'),'R4_LAUNCH_CUSTODY_CUSTODIAN_EXITED');
    assert((await waiting).error || owned.root.channel.commands.length===3);
    const observed=JSON.parse(await readMeasured('witness-proof.json'));
    assert.equal(observed.observed,0);
    assert.equal(observed.failure,'CAL_API_EFFECTS_PERMIT_EXPIRED_OR_CANCELLED');
    assert(!fs.existsSync(path.join(operationRoot,'native-effects-permit.bin')));
    assert(!fs.existsSync(path.join(operationRoot,leaf)));
    assert.equal(owned.root.channel.commands.length,3);
    await assert.rejects(owned.root.releaseCommonOnce());
    names.forEach((name,index)=>assert.deepEqual(bytes(state,name),originals[index]));
    assert(!fs.existsSync(path.join(state,reservation+'-released.json')));
    fs.writeFileSync(path.join(folder,'witness-stop'),'STOP',{flag:'wx'});
    assert.equal(await readMeasured('witness-done'),'DONE');
    return {custodianLostAtExclusiveStage:true,exactRefusal:true,
            benignWitnessInvocations:0,onlyOneStartCommand:true,
            reservationRecordsPreserved:3,releaseReceiptAbsent:true};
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
        assert.equal(path.basename(safe),'vm-dsg-shared-api-probe-r18-r2-permesso-consolidato-20261208');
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
        assert.equal(hash(fs.readFileSync(compiler)),'a1fee0829fc6f0b8ef80e19d7f1aa7f85b23ccfb01a978c6de6a45cc9bccc9a7');
        const result=cp.spawnSync(python,['-I','-S','-B',compiler,stage,candidate],{encoding:'utf8'});
        createdCandidate=fs.existsSync(candidate);
        assert.equal(result.status,0,result.stderr);
        const frozen=JSON.parse(result.stdout);
        assert.equal(frozen.descriptorRows,78);
        const instances=[];
        const selected=process.argv[2]===undefined?frozen.descriptors:[frozen.descriptors[Number(process.argv[2])]];
        assert(selected.every(Boolean));
        for(const row of selected) {
            const context=setup(row,common,stage,arb,rq,resources,frozen.descriptors.indexOf(row)===0);
            await start(context);
            instances.push(context);
        }
        const outcomes=await Promise.allSettled(instances.map(context=>prepare(context,common)));
        const results=outcomes.map(outcome=>{
            if(outcome.status==='rejected')throw outcome.reason;
            return outcome.value;
        });
        const starts=(await Promise.allSettled(instances.map(context=>
            context.loseCustodian?exerciseFault(context):exerciseStart(context)))).map(result=>{
                if(result.status==='rejected')throw result.reason;
                return result.value;
            });
        console.log(JSON.stringify({schema:'BKL046_R18_R2_INTEGRATED_EFFECTS_PERMIT_STAGE_LOSS_V1',results,starts,frozenFiles:frozen.files,
            descriptorRows:frozen.descriptorRows,productionPolicyInstalled:false,
            ephemeralCommonAndScientificReviews:true,canonicalRegistryAccesses:0,nativeAdmissionRequested:false,pixInsightStarted:false},null,2));
    } catch(error) {
        for(const item of resources) for(const child of item.children.values()) if(child.errors) console.error(child.errors);
        throw error;
    } finally {await cleanup(resources,createdCandidate);}
}

main().catch(error=>{console.error(error);process.exitCode=1;});
