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
const CONTROLLER_PIN='fff46b27229794f5e10116cbb50c788fe24c9a6166ed4dd9130bbbccaf5f698e';
const COMPOSITION_FIELDS=['manifestRaw','subjectRaw','arbRaw','rqRaw','enrollmentBindingRaw'];
const BASE='C:/ProgramData/DSG-DECam-V4';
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

const {bindRun,nativeParent}=dependency('BKL046-MARS-DECam-Sessione-Annullabile-R5-20261210/sessione-annullabile.cjs',
    'cfc6c09b1516673b2989e01d826dbaa4b833357f7e8b37d5f06f21296445fb82');
function productionRunner(composition){
    const {startController}=require(checked(path.join(__dirname,'avvio-controllore.cjs'),
        '1150ad667417aaca4facee1ddae0a08ff3c11df9173b1769637766f0b39d9ae7'));
    const {source}=dependency('BKL046-MARS-DECam-Attestazione-Servizio-R5-20261210/collega.cjs',
        '520bf276946665a1e2ee27500106e28fd70bb4df363791e047e81dad36a48c6b');
    const {verifyChain}=dependency('BKL046-MARS-DECam-Fiducia-Osservatore-V4-20261210/autorita.cjs',
        '2b098d70d5139428bbe214bc4d53593c8c7eb2e450f57f3ae849be2caaaf09e0');
    const {startBridge}=dependency('BKL046-MARS-DECam-Sessione-Annullabile-R5-20261210/trasporto.cjs',
        '1e450f1e2dda5c21c9e45ee75385ae2cacc00de4e0fce13bbc807b893aa04063');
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
