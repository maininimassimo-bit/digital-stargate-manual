'use strict';

const {createHash}=require('node:crypto');
const {spawnSync}=require('node:child_process');
const fs=require('node:fs');
const path=require('node:path');
const TRUST='fb77a6a007f3f49f12832c0d36aec1c01fc5c2e852b8373f0cddb59a4b313906';
const PYTHON='C:/Program Files/DSG-MARS-v12-Signer/python/python.exe';
const PYTHON_PIN='c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d';
const NODE='C:/Program Files/DSG-MARS-v12-Signer/node.exe';
const NODE_PIN='b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484';
const IDENTITY_PIN='ebe313681483e5c8a35cee39bde892bcd68d99df9dc00af605fab654430bc523';
const CONTROLLER_PIN='b0bdc5b30943bf30541c7b49bd5386bba6ed076562315dacf443ae1372850589';
const COMPOSITION_FIELDS=['manifestRaw','subjectRaw','arbRaw','rqRaw','enrollmentBindingRaw'];
const BASE='C:/ProgramData/DSG-DECam-V4';
const HASH=/^[a-f0-9]{64}$/;
const NONCE=/^[a-f0-9]{32}$/;
const SID=/^S-1-5-21-(?:[0-9]+-){3}[0-9]+$/;
const hash=raw=>createHash('sha256').update(raw).digest('hex');
function need(ok,label){if(!ok)throw Error(label);}

function checked(file,pin){
    const location=path.normalize(file);
    need(path.isAbsolute(location)&&fs.realpathSync.native(location).toLowerCase()===location.toLowerCase()&&
         hash(fs.readFileSync(location))===pin,'DECAM_ADMIN_SESSION_CODE_PIN');
    return location;
}
function member(relative,pin){return checked(path.resolve(__dirname,'..',relative),pin);}
function dependency(relative,pin){return require(member(relative,pin));}

function localIdentity(python){
    const runtime=checked(python,PYTHON_PIN);
    const probe=checked(path.join(__dirname,'identita-launcher.py'),IDENTITY_PIN);
    const child=spawnSync(runtime,['-I','-S','-B',probe],{encoding:'utf8',timeout:5000,maxBuffer:8192,windowsHide:true});
    need(child.status===0,'DECAM_ADMIN_SESSION_IDENTITY');
    return JSON.parse(child.stdout);
}

function nativeParent(launcher){
    const {imageSha256,...facts}=launcher;
    return {facts,imageSha256};
}

function bindRun({readAuthority,observeIdentity,policy,startBridge,startController,runNative,controller}){
    need([readAuthority,observeIdentity,policy,startBridge,startController,runNative].every(fn=>typeof fn==='function'),
         'DECAM_ADMIN_SESSION_CONFIG');
    let entered=false;
    return async function run(options,{usage,operatorSid,signal}){
        need(!entered&&!signal?.aborted,'DECAM_ADMIN_SESSION_ONCE');
        entered=true;
        const reviewed=readAuthority(options.chain);
        need(NONCE.test(reviewed?.enrollment?.sessionNonce)&&HASH.test(reviewed?.subjectSha256),
             'DECAM_ADMIN_SESSION_AUTHORITY');
        const {launcher,userSid}=observeIdentity();
        need(launcher?.pid===process.pid&&launcher.session>0&&SID.test(userSid)&&operatorSid===userSid,
             'DECAM_ADMIN_SESSION_LOCAL_OPERATOR');
        const policySha256=policy();
        need(HASH.test(policySha256)&&!signal?.aborted,'DECAM_ADMIN_SESSION_POLICY');
        const bridge=await startBridge({parent:launcher,nonce:reviewed.enrollment.sessionNonce});
        let failed=false;
        try{
            const control=Object.freeze({
                nonce:reviewed.enrollment.sessionNonce,policySha256,subjectSha256:reviewed.subjectSha256,
                launcher,bridge:bridge.facts,userSid,composition:reviewed.composition,
            });
            reviewed.recheckComposition?.();
            const server=await startController({controller,config:control,signal});
            need(server?.session===launcher.session&&server.pid!==launcher.pid&&!signal?.aborted,
                 'DECAM_ADMIN_SESSION_CONTROLLER');
            await bridge.bind(server);
            reviewed.recheckComposition?.();
            return await runNative(options,{
                parent:nativeParent(launcher),
                startDeployment(input){reviewed.recheckComposition?.();return bridge.startDeployment(input);},
                startOperator(input){reviewed.recheckComposition?.();return bridge.startOperator(input);},
                policySha256,usage,operatorSid,
            });
        }catch(error){
            failed=true;
            throw error;
        }finally{
            await bridge.close().catch(error=>{if(!failed)throw error;});
        }
    };
}

function productionRunner(composition){
    const {startController}=require(checked(path.join(__dirname,'avvio-controllore.cjs'),
        'cc6251a62b94bf5e5eba425806e745e1107b09c04ca614e470d1e07d91bd5a10'));
    const {source}=dependency('BKL046-MARS-DECam-Attestazione-Servizio-R5-20261210/collega.cjs',
        '520bf276946665a1e2ee27500106e28fd70bb4df363791e047e81dad36a48c6b');
    const {verifyChain}=dependency('BKL046-MARS-DECam-Fiducia-Osservatore-V4-20261210/autorita.cjs',
        '2b098d70d5139428bbe214bc4d53593c8c7eb2e450f57f3ae849be2caaaf09e0');
    const {startBridge}=dependency('BKL046-MARS-DECam-Ponte-Controllore-R5-20261210/trasporto.cjs',
        'd1dac7706ed959e3538be575abd7e8275b84cb8d1da151a2c8dc3552654253b8');
    const {runWithDeployment}=dependency('BKL046-MARS-DECam-Preparazione-SCM-R5-20261210/launcher.cjs',
        'befc390df955dfc6c251a74f156ce2087860cf1a048ee5fd92475acc8d22a120');
    const controller=checked(path.join(__dirname,'controllore.py'),CONTROLLER_PIN);
    const observe=source(PYTHON);
    const {verifyCandidate}=require(checked(path.join(__dirname,'verifica.cjs'),'dfc1d2a9c450126290a5019ce2c9e5709c4c0f0ddb20036debbf69f645332381'));
    return bindRun({startBridge,startController,controller,
        observeIdentity(){
            checked(NODE,NODE_PIN);
            const identity=localIdentity(PYTHON);
            need(path.normalize(identity.launcher.exe).toLowerCase()===path.normalize(NODE).toLowerCase()&&
                 identity.launcher.imageSha256===NODE_PIN,'DECAM_ADMIN_SESSION_RUNTIME');
            return identity;
        },
        readAuthority(chain){
            const trust=observe();
            need(trust.status==='ATTESTED'&&chain?.trustSha256===TRUST&&Buffer.isBuffer(chain.trustRaw)&&
                hash(chain.trustRaw)===TRUST,'DECAM_ADMIN_SESSION_ATTESTATION');
            const reviewed=verifyChain(chain);
            const now=Date.now();
            need(reviewed.owner.notBeforeMs<=now&&now<reviewed.owner.expiresAtMs&&
                reviewed.enrollment.notBeforeMs<=now&&now<reviewed.enrollment.expiresAtMs,
                'DECAM_ADMIN_SESSION_ENROLLMENT_EXPIRED');
            need(composition && Buffer.isBuffer(composition.manifestRaw),'DECAM_ADMIN_SESSION_COMPOSITION');
            const complete=verifyCandidate({...composition,root:path.dirname(__dirname),chain});
            need(complete.enrollmentSha256===reviewed.enrollmentSha256 &&
                 complete.sessionNonce===reviewed.enrollment.sessionNonce,'DECAM_ADMIN_SESSION_COMPOSITION');
            const evidence=Object.freeze(Object.fromEntries(COMPOSITION_FIELDS.map(field=>[
                field,composition[field].toString('base64'),
            ])));
            return {...reviewed,composition:evidence,recheckComposition:complete.recheck};
        },
        policy(){
            checked(path.join(BASE,'deployment-r5/runtime/manifest.json'),
                '1e55fb36c207c5ccecd978bda17c7bfba5dcaf6188b6d1c33a911738a779f64c');
            checked(path.join(BASE,'operativo-r5/manifest-installazione.json'),
                '3a48755453cb0d939bd313646219ebfd9e3f2ca9897c018693824fb448a904ce');
            const target=path.normalize(path.join(BASE,'deployment-r5/policy.json'));
            const info=fs.lstatSync(target);
            need(info.isFile()&&!info.isSymbolicLink()&&info.nlink===1&&info.size>0&&info.size<=4096&&
                fs.realpathSync.native(target).toLowerCase()===target.toLowerCase(),'DECAM_ADMIN_SESSION_POLICY');
            return hash(fs.readFileSync(target));
        },
        runNative(options,bindings){
            return runWithDeployment({...options,python:path.normalize(PYTHON)},bindings);
        },
    });
}
module.exports={bindRun,productionRunner,localIdentity,nativeParent};
