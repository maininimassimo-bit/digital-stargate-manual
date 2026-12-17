'use strict';

const vm=require('node:vm');

const COMMON='K:/DigitalStarGate/pixinsight-coordination-20261114-r1/';
const ROOT=COMMON+'coordinator.py';
const ARCHIVE='O:/dsg-shared-r4-permanent-v3';
const NAMES=['CURRENT.json','MANIFEST-R4.json','ARB-R4.md','RQ-R4.md','coordinator.py','original-parent-adapter.cjs'];
const PYTHON='C:/Program Files/DSG-MARS-v12-Signer/python/python.exe';
const SHA=/^[a-f0-9]{64}$/;
const HEX32=/^[a-f0-9]{32}$/;
const UINT=/^[1-9][0-9]{0,19}$/;
const HANDOFF='DSG_PARENT_IDENTITY_FD3_V2';
const GUARD_BOOTSTRAP=[
    'import hashlib,os,pathlib,stat,sys',
    'p=pathlib.Path(sys.argv[1])',
    'assert p.is_absolute()',
    'for ancestor in [p,*p.parents]:',
    ' info=ancestor.lstat()',
    ' assert not stat.S_ISLNK(info.st_mode) and not getattr(info,"st_file_attributes",0)&1024',
    'with p.open("rb") as stream:',
    ' info=os.fstat(stream.fileno()); raw=stream.read(1048577)',
    'assert stat.S_ISREG(info.st_mode) and info.st_nlink==1 and info.st_size==len(raw) and 0<len(raw)<=1048576',
    'assert hashlib.sha256(raw).hexdigest()==sys.argv[2]',
    'sys.argv=[str(p),*sys.argv[3:]]',
    'exec(compile(raw,str(p),"exec"),{"__name__":"__main__","__file__":str(p)})',
].join('\n');

function need(ok,reason) {
    if(!ok) throw Error('API_PROBE_R18_COORDINATOR_'+reason);
}
function row(item) {
    need(item&&Object.keys(item).sort().join(',')==='byteLength,path,sha256'&&
         typeof item.path==='string'&&typeof item.sha256==='string'&&SHA.test(item.sha256)&&
         Number.isSafeInteger(item.byteLength)&&item.byteLength>0&&item.byteLength<=1048576,'ROW');
}

function createCoordinatorAuthority(host, policy) {
    const read=host.fs.readFileSync, hash=host.crypto.createHash, spawn=host.cp.spawn;
    need(policy&&Object.keys(policy).sort().join(',')==='common,handoff,lock,python'&&
         Array.isArray(policy.common)&&policy.common.length===NAMES.length,'POLICY');
    const common=policy.common.map(item=>Object.freeze({...item}));
    common.forEach(row);
    const files=new Map(common.map(item=>[item.path,item]));
    need(files.size===NAMES.length&&NAMES.every(name=>files.has(COMMON+name)),'COMMON_FILES');
    const handoff=Object.freeze({...policy.handoff});
    const runtime=Object.freeze({...policy.python});
    row(handoff);row(runtime);
    need(handoff.path.startsWith('O:/dsg-shared-runtime-v3/')&&!handoff.path.includes('..')&&
         handoff.path.endsWith('/handoff.cjs')&&runtime.path===PYTHON,'PINNED_RUNTIME');
    need(Array.isArray(policy.lock)&&policy.lock.length===2&&typeof policy.lock[0]==='string'&&
         UINT.test(policy.lock[0])&&typeof policy.lock[1]==='string'&&HEX32.test(policy.lock[1]),'LOCK_PIN');
    const lock=Object.freeze([...policy.lock]);
    const observations=new WeakMap();

    function verified(item) {
        const raw=Buffer.from(read.call(host.fs,item.path));
        need(raw.length===item.byteLength&&hash.call(host.crypto,'sha256').update(raw).digest('hex')===item.sha256,
             'PIN_CHANGED:'+item.path);
        return raw;
    }
    function check(descriptor) {
        need(host.fs.readFileSync===read&&host.crypto.createHash===hash&&host.cp.spawn===spawn,'ORIGINAL_HOST');
        const currentBytes=new Map();
        for(const pin of common) {
            currentBytes.set(pin.path,verified(pin));
            const fromDescriptor=descriptor.rows.find(item=>item.path===pin.path);
            need(fromDescriptor&&fromDescriptor.sha256===pin.sha256&&fromDescriptor.byteLength===pin.byteLength,
                              'COMMON_DESCRIPTOR_DIVERGENCE');
        }
        const normalize=value=>typeof value==='string'?value.replaceAll(String.fromCharCode(92),'/'):'';
        const current=JSON.parse(currentBytes.get(COMMON+'CURRENT.json').toString('utf8'));
        const manifest=files.get(COMMON+'MANIFEST-R4.json');
        need(current.protocol==='DSG_PI_COMMON_COORDINATION_R4'&&current.identityProtocol===HANDOFF&&
             current.state==='COMMON_POLICY_REQUIRES_QUALIFIED_BINDINGS'&&
             JSON.stringify(current.participants)==='["BKL-046","BKL-049","BKL-051"]'&&
             normalize(current.root)===COMMON.slice(0,-1)&&normalize(current.sharedState)===COMMON+'state'&&
             normalize(current.manifest)===manifest.path&&current.manifestSha256===manifest.sha256&&
             current.reviewedGuardianSha256===files.get(ROOT).sha256&&
             current.newScientificPlanBindingRequired===true&&current.processAdoptionAllowed===false&&
             current.recoveryOrAutomaticRetryProvided===false,'COMMON_CURRENT_SCOPE');
        for(const review of ['ARB-R4.md','RQ-R4.md']){
            const item=current.reviews?.[review], pinned=files.get(COMMON+review);
            need(item?.result==='APPROVED'&&normalize(item.path)===pinned.path&&item.sha256===pinned.sha256,
                 'COMMON_CURRENT_REVIEW');
        }
        const reviewedFiles=JSON.parse(currentBytes.get(manifest.path).toString('utf8'));
        need(Array.isArray(reviewedFiles)&&reviewedFiles.length===2,'COMMON_MANIFEST');
        for(const name of ['coordinator.py','original-parent-adapter.cjs']){
            const target=files.get(COMMON+name);
            need(reviewedFiles.filter(item=>normalize(item.Path)===target.path&&
                 typeof item.Hash==='string'&&item.Hash.toLowerCase()===target.sha256).length===1,
                 'COMMON_MANIFEST_SOURCE');
        }
        const handoffRow=descriptor.rows.find(item=>item.path===handoff.path);
        need(handoffRow&&handoffRow.sha256===handoff.sha256&&handoffRow.byteLength===handoff.byteLength,'HANDOFF_DESCRIPTOR_DIVERGENCE');
        verified(handoff);
        verified(runtime);
        return current;
    }
    function load(raw,file,imports) {
        const module={exports:{}};
        vm.runInThisContext('(function(module,require){'+raw.toString('utf8')+'\n})',{filename:file})(module,id=>{
            need(Object.hasOwn(imports,id),'REQUIRE');
            return imports[id];
        });
        return module.exports;
    }
    function archiveId(descriptor) {
        const pin=descriptor.storageContract;
        row(pin);
        const rowInDescriptor=descriptor.rows.filter(item=>item.path===pin.path);
        need(rowInDescriptor.length===1&&rowInDescriptor[0].sha256===pin.sha256&&
             rowInDescriptor[0].byteLength===pin.byteLength,'ARCHIVE_STORAGE_DESCRIPTOR_DIVERGENCE');
        const contract=JSON.parse(verified(pin).toString('utf8'));
        const permanent=contract.pins?.permanent;
        const identity=permanent?.ancestry?.at(-1);
        need(contract.protocol==='DSG_CAL_API_STORAGE_V1'&&contract.status==='QUALIFIED'&&
             permanent?.path===ARCHIVE&&Array.isArray(identity)&&identity.length===2&&identity[0]===ARCHIVE&&
             Array.isArray(identity[1])&&identity[1].length===3&&
             identity[1].every(value=>typeof value==='string'&&/^[1-9][0-9]{0,38}$/.test(value))&&
             permanent.device===identity[1][0]&&BigInt(identity[1][0])<2n**64n&&
             BigInt(identity[1][1])<2n**128n,'ARCHIVE_STORAGE_ID');
        return identity[1][0]+':'+identity[1][1];
    }
    function jobPlanFromDescriptor(descriptor) {
        const plan=descriptor.plan;
        row(plan);
        const matches=descriptor.rows.filter(item=>item.path===plan.path);
        need(matches.length===1&&matches[0].sha256===plan.sha256&&matches[0].byteLength===plan.byteLength&&
             plan.sha256===descriptor.scope.planSha256&&
             plan.sha256==='315a9ad41e61088e9f4070115131019bba5cdb27b341eff51474f40bdc0664f1'&&
             plan.byteLength===13013,'JOB_PLAN_DESCRIPTOR');
        verified(plan);
        return Object.freeze({...plan});
    }
    function bind(descriptor, operation, capture) {
        check(descriptor);
        const archiveRootId=archiveId(descriptor);
        const jobPlan=jobPlanFromDescriptor(descriptor);
        need(operation===descriptor.scope.operationRef&&typeof capture==='function','SCOPE');
        const adapter=files.get(COMMON+'original-parent-adapter.cjs'), guardian=files.get(ROOT);
        const protocol=load(verified(handoff),handoff.path,{'node:crypto':host.crypto});
        const guardedSpawn={spawn(executable,args,options){
            check(descriptor);
            need(archiveId(descriptor)===archiveRootId,'ARCHIVE_STORAGE_ID_CHANGED');
            need(JSON.stringify(jobPlanFromDescriptor(descriptor))===JSON.stringify(jobPlan),'JOB_PLAN_CHANGED');
            need(executable===PYTHON&&JSON.stringify(args)===JSON.stringify(['-I','-S','-B',ROOT,
                 '--milestone','BKL-051','--operation',operation,'--guardian','--identity-v2','--launch-custody-v1',
                 '--archive-root-id-v1',archiveRootId,'--job-plan-v1',jobPlan.path,jobPlan.sha256,String(jobPlan.byteLength)]),
                 'GUARDIAN_INVOCATION');
            const child=spawn.call(host.cp,executable,['-I','-S','-B','-c',GUARD_BOOTSTRAP,ROOT,
                guardian.sha256,...args.slice(4)],options);
            return capture(child);
        }};
        const {startOriginal}=load(verified(adapter),adapter.path,{'node:child_process':guardedSpawn,
                                                            'node:path':require('node:path'),'./handoff.cjs':protocol});
        return parameters=>{
            need(parameters.python===PYTHON&&parameters.identityProtocol===HANDOFF&&
                 parameters.milestone==='BKL-051'&&parameters.operation===operation,'ADAPTER_REQUEST');
            return startOriginal({...parameters,launchCustody:true,lockPin:lock,archiveRootId,jobPlan});
        };
    }
    function observeArchivedRelease(descriptor,reservation) {
        const current=check(descriptor);
        const operation=descriptor.scope?.operationRef;
        const observer=current.archiveObserver;
        need(typeof operation==='string'&&HEX32.test(operation)&&typeof reservation==='string'&&
             /^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/.test(reservation),'OBSERVER_SCOPE');
        const validId=value=>Array.isArray(value)&&value.length===2&&typeof value[0]==='string'&&
             UINT.test(value[0])&&BigInt(value[0])<2n**64n&&typeof value[1]==='string'&&
             HEX32.test(value[1])&&value[1]!=='0'.repeat(32);
        need(observer&&Object.keys(observer).sort().join(',')==='archiveId,lockId,protocol,stateIds'&&
             observer.protocol==='DSG_R4_ARCHIVE_OBSERVER_V1'&&Array.isArray(observer.stateIds)&&
             observer.stateIds.length===4&&observer.stateIds.every(validId)&&validId(observer.lockId)&&
             JSON.stringify(observer.lockId)===JSON.stringify(lock)&&validId(observer.archiveId),'OBSERVER_AUTHORITY');
        const observedArchive=observer.archiveId[0]+':'+BigInt('0x'+Buffer.from(observer.archiveId[1],'hex').reverse().toString('hex'));
        need(observedArchive===archiveId(descriptor),'OBSERVER_ARCHIVE_BINDING');
        const guardian=files.get(ROOT), configuration=files.get(COMMON+'CURRENT.json');
        let owner=observations.get(descriptor);
        if(owner) {
            need(owner.operation===operation&&owner.reservation===reservation,'ORIGINAL_OBSERVER_REQUEST');
        } else {
            // Reserve before doing IO. A failed spawn does not authorize a retry.
            owner={operation,reservation,child:null,promise:null};
            observations.set(descriptor,owner);
            owner.promise=new Promise((resolve,reject)=>{
                const child=spawn.call(host.cp,PYTHON,['-I','-S','-B','-c',GUARD_BOOTSTRAP,ROOT,guardian.sha256,
                    '--observe-archive-v1',configuration.sha256,operation,reservation],
                    {windowsHide:true,stdio:['ignore','pipe','pipe']});
                owner.child=child;
                const pid=child.pid, handle=child._handle, signal=child.kill;
                const stdout=child.stdout, stderr=child.stderr;
                let output=Buffer.alloc(0), errors=0, failure=null, closed=false;
                const fail=error=>{
                    if(!failure){failure=error;reject(error);}
                };
                const expires=performance.now()+60000;
                const deadline=setTimeout(()=>{
                    fail(Error('R4_OBSERVER_EXECUTION_DEADLINE'));
                    if(closed||child.exitCode!==null||child.signalCode!==null)return;
                    if(!Number.isSafeInteger(pid)||pid<=0||!handle||child.pid!==pid||
                        child._handle!==handle||child.kill!==signal||typeof signal!=='function')return;
                    // The launched program only reads the registry and archive, with no descendants.
                    try { signal.call(child); } catch { /* The failed observation stays retired. */ }
                },60000);
                child.on('error',fail);stdout.on('error',fail);stderr.on('error',fail);
                stdout.on('data',data=>{
                    if(failure)return;
                    if(!Buffer.isBuffer(data)||output.length+data.length>4096){fail(Error('R4_OBSERVER_OUTPUT_BOUND'));return;}
                    output=Buffer.concat([output,data]);
                });
                stderr.on('data',data=>{
                    if(failure)return;
                    errors+=data.length;
                    if(errors>4096)fail(Error('R4_OBSERVER_ERROR_BOUND'));
                });
                child.once('close',(code,signal)=>{
                    closed=true;
                    clearTimeout(deadline);
                    if(failure)return;
                    if(performance.now()>=expires){fail(Error('R4_OBSERVER_EXECUTION_DEADLINE'));return;}
                    try {
                        need(child.stdout===stdout&&child.stderr===stderr&&child.pid===pid&&
                             code===0&&signal===null&&errors===0,'OBSERVER_CHILD_CLOSE');
                        const found=JSON.parse(output.toString('utf8'));
                        need(found&&Object.keys(found).sort().join(',')==='operation,protocol,reservation,status'&&
                            found.protocol==='DSG_R4_ARCHIVE_OBSERVATION_V1'&&found.operation===operation&&found.reservation===reservation&&
                            ['VERIFIED_RELEASE','PRESERVE_UNCERTAIN','PRESERVE_ACTIVE','PRESERVE_ARCHIVE_ABSENT',
                             'PRESERVE_UNCOMMITTED','PRESERVE_MARKER_WITHOUT_RECEIPT'].includes(found.status),'OBSERVER_RESPONSE');
                        resolve(Object.freeze({...found,observedAtUtc:new Date().toISOString()}));
                    } catch(error) {fail(error);}
                });
            });
        }
        let wait;
        return Promise.race([
            owner.promise,
            new Promise(resolve=>{
                wait=setTimeout(()=>resolve(Object.freeze({
                    protocol:'DSG_R4_ARCHIVE_OBSERVATION_V1',operation,reservation,
                    status:'WAIT_SAME_ARCHIVE_OBSERVATION',
                })),5000);
            }),
        ]).finally(()=>clearTimeout(wait));
    }
    return Object.freeze({check,bind,observeArchivedRelease});
}

module.exports={createCoordinatorAuthority};
