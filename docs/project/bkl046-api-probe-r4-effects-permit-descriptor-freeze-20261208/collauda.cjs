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

function verifyRuntimePins(root, common) {
    const script=[
        'import ast,json,pathlib,sys',
        'tree=ast.parse(pathlib.Path(sys.argv[1]).read_bytes())',
        'target=[n for n in tree.body if isinstance(n,ast.Assign) and [getattr(t,"id",None) for t in n.targets]==["_DATA"]]',
        'assert len(target)==1',
        'print(json.dumps(json.loads(ast.literal_eval(target[0].value.args[0]))["EXTERNAL_CODE_ROWS"]))',
    ].join('\n');
    const file=path.join(root,'project/tools/scientific_transients/probe_runtime_pins.py');
    const pins=JSON.parse(cp.execFileSync(python,['-I','-S','-B','-c',script,file],{encoding:'utf8'}));
    assert.equal(pins.length,5);
    for(const row of pins){
        assert(row.path.startsWith(commonRoot));
        const raw=common.files[row.path.slice(commonRoot.length)];
        assert.equal(hash(raw),row.sha256);
        assert.equal(raw.length,row.byteLength);
    }
    const preflight=JSON.parse(bytes(root,'PREFLIGHT-PINS.json'));
    assert.equal(preflight.current.sha256,common.currentSha256);
    const manifest=JSON.parse(bytes(root,'SOURCES-MANIFEST.json'));
    for(const name of ['probe_effects_file','probe_effects_permit','probe_parent_factory']){
        const module=manifest.modules.filter(row=>row.name==='tools.scientific_transients.'+name);
        assert.equal(module.length,1);
        const content=bytes(root,'project/'+module[0].path);
        assert.equal(hash(content),module[0].sha256);
        assert.equal(content.length,module[0].byteLength);
        assert(module[0].isPackage===false);
    }
}

function checkLaunchers(root, frozen, common, arb, rq) {
    const logical=frozen.logicalRoot+'/';
    const scope='FULL_API_PROBE_OPERATION';
    const reviewPolicy=encode({protocol:'DSG_CAL_API_PROBE_REVIEW_POLICY_V1',scope,
                              arbPublic:pub(arb),rqPublic:pub(rq)});
    const commonPins=['CURRENT.json','MANIFEST-R4.json','ARB-R4.md','RQ-R4.md','coordinator.py','original-parent-adapter.cjs']
        .map(name=>pin(commonRoot+name,common.files[name]));
    const policy=encode({protocol:'DSG_BKL051_R18_PERSISTENT_POLICY_V1',machine:'DSG-SHARED',
        reviewPolicySha256:hash(reviewPolicy),coordination:{common:commonPins,
            handoff:pin(logical+'handoff.cjs',common.files['handoff.cjs']),lock:['1','a'.repeat(32)],
            python:pin(python,fs.readFileSync(python))}});
    let launchAttempts=0;
    const mount=new Map(Object.entries(common.files).map(([name,value])=>[commonRoot+name,value]));
    for(const name of forTree(root))mount.set(logical+name,bytes(root,name));
    const host={fs:{readFileSync(file){
        assert(!file.includes('/state/'),file);
        return mount.has(file)?mount.get(file):fs.readFileSync(file);
    },...Object.fromEntries(['openSync','readSync','writeSync','fstatSync','lstatSync','fsyncSync','closeSync']
        .map(name=>[name,()=>assert.fail('Unexpected publication IO: '+name)]))},crypto,
        cp:{spawn(){launchAttempts++;assert.fail('Unexpected process creation');}},
        require(name){assert(['node:path','node:vm','node:crypto','node:child_process','node:fs','node:readline'].includes(name));return require(name);}
    };
    const persist=require(path.join(root,'persistent_launcher.cjs'));
    const protect=require(path.join(root,'protected_entry.cjs'));
    assert.throws(()=>protect.loadProtectedLauncher(host,policy,reviewPolicy),/PROTECTED_POLICY_UNATTESTED/);
    const launcher=persist.composePinnedLauncher(host,policy,hash(policy),reviewPolicy);
    const results=[];
    for(const row of frozen.descriptors){
        const name='candidate-descriptor-'+row.operation+'.json';
        const raw=bytes(root,name);
        assert.equal(hash(raw),row.descriptorSha256);
        const descriptor=JSON.parse(raw);
        for(const row of descriptor.rows){
            const raw=host.fs.readFileSync(row.path);
            assert.equal(raw.length,row.byteLength,row.path);
            assert.equal(hash(raw),row.sha256,row.path);
        }
        const body={protocol:'DSG_CAL_API_PROBE_SIGNED_REVIEW_V1',scope,decision:'APPROVED',
                  subjectSha256:row.descriptorSha256,operationRef:row.operation,nativeStarted:false};
        const namedArb=logical+'fixture-arb-'+row.operation+'.json', namedRq=logical+'fixture-rq-'+row.operation+'.json';
        const signedArb=sign({...body,role:'ARB',evidenceSha256:hash(Buffer.from('fixture scientific ARB'))},arb);
        const signedRq=sign({...body,role:'RQ',evidenceSha256:hash(Buffer.from('fixture scientific RQ')),
                             arbSha256:hash(signedArb)},rq);
        mount.set(namedArb,signedArb);mount.set(namedRq,signedRq);
        const reviews={ARB:pin(namedArb,signedArb),RQ:pin(namedRq,signedRq)};
        for(const leaf of ['probe_effects_file.py','probe_effects_permit.py','probe_parent_factory.py']){
            const rowPath=logical+'project/tools/scientific_transients/'+leaf;
            assert.equal(descriptor.rows.filter(entry=>entry.path===rowPath).length,1);
        }
        const exact=pin(logical+name,raw), owner=launcher.install(exact,reviews);
        assert.equal(owner.root.scope.operationRef,row.operation);
        assert.throws(()=>owner.bindPublication(),/ORIGINAL_PREPARE_REQUIRED_FOR_PUBLICATION/);
        assert.throws(()=>launcher.install(exact,reviews),/OPERATION_ONCE/);
        results.push({rows:descriptor.rows.length,rootLoaded:true,pinReviewBound:true});
    }
    assert.equal(launchAttempts,0);
    return results;
}

function main(){
    const arb=crypto.generateKeyPairSync('ed25519'),rq=crypto.generateKeyPairSync('ed25519');
    const common=commonFiles(arb,rq);
    const scratch=fs.mkdtempSync(path.join(__dirname,'DSG-freeze-'));
    assert.equal(path.dirname(fs.realpathSync(scratch)),fs.realpathSync(__dirname));
    try {
        const input=path.join(scratch,'common');
        fs.mkdirSync(input);
        for(const [name,raw] of Object.entries(common.files))fs.writeFileSync(path.join(input,name),raw,{flag:'wx'});
        const a=path.join(scratch,'first'),b=path.join(scratch,'second');
        const build=dest=>JSON.parse(cp.execFileSync(python,['-I','-S','-B',path.join(__dirname,'congela.py'),input,dest],
                                                    {encoding:'utf8',windowsHide:true}));
        const first=build(a), second=build(b);
        assert.deepEqual(first,second);
        const files=forTree(a);
        assert.deepEqual(files,forTree(b));
        for(const name of files)assert.deepEqual(bytes(a,name),bytes(b,name),name);
        verifyRuntimePins(a,common);
        const checked=checkLaunchers(a,first,common,arb,rq);
        if(process.argv[2]){
            const out=path.resolve(process.argv[2]);
            assert.equal(path.dirname(out),fs.realpathSync(__dirname));
            assert(!fs.existsSync(out));
            fs.cpSync(a,path.join(out,'launcher'),{recursive:true,errorOnExist:true});
            fs.cpSync(input,path.join(out,'test-common'),{recursive:true,errorOnExist:true});
            fs.writeFileSync(path.join(out,'frozen.json'),JSON.stringify(first,null,2)+'\n',{flag:'wx'});
        }
        console.log(JSON.stringify({schema:'BKL046_R18_R2_EFFECTS_PERMIT_DESCRIPTOR_FREEZE_VALIDATION_V1',
            files:files.length,pythonModules:first.pythonModules,checks:checked,
            pythonCommonPinsMatchNode:true,verifiedReplica:true,ephemeralCommonAndScientificReviews:true,
            productionTrustAttested:false,productionFilesWritten:false,canonicalRegistryAccesses:0,
            nativeAdmissionRequested:false,pixInsightStarted:false},null,2));
    } finally {
        const safe=fs.realpathSync(scratch);
        assert.equal(path.dirname(safe),fs.realpathSync(__dirname));
        assert(path.basename(safe).startsWith('DSG-freeze-'));
        fs.rmSync(safe,{recursive:true});
    }
}
main();
