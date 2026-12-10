'use strict';

const {execFile}=require('node:child_process');
const {createHash}=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const PYTHON='C:/Program Files/DSG-MARS-v12-Signer/python/python.exe';
const PYTHON_PIN='c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d';
const CONTROLLER_PIN='fff46b27229794f5e10116cbb50c788fe24c9a6166ed4dd9130bbbccaf5f698e';
const BRIDGE_PIN='d3b7c141713139a65ef3d034e1b8574048bc0b5c161982e7446b54c1c4be397b';
const ROOT='C:/ProgramData/DSG-DECam-V4/controller-composition-r5';
const LIMIT=184320;
const hash=raw=>createHash('sha256').update(raw).digest('hex');
function need(ok,label){if(!ok)throw Error(label);}

function checked(file,pin){
    const name=path.normalize(file);
    need(fs.existsSync(name),'DECAM_ADMIN_START_PROTECTED_FILES_ABSENT');
    const info=fs.lstatSync(name);
    need(info.isFile()&&!info.isSymbolicLink()&&info.nlink===1&&
        fs.realpathSync.native(name).toLowerCase()===name.toLowerCase()&&
        hash(fs.readFileSync(name))===pin,'DECAM_ADMIN_START_PROTECTED_PIN');
    return name;
}

function startController({controller,config,signal}){
    need(!signal?.aborted&&config?.launcher?.pid===process.pid,'DECAM_ADMIN_START_CONTEXT');
    checked(controller,CONTROLLER_PIN);
    const protectedFolder=path.join(ROOT,path.basename(__dirname));
    checked(path.join(protectedFolder,'controllore.py'),CONTROLLER_PIN);
    const bridge=checked(path.join(protectedFolder,'ponte-avvio.py'),BRIDGE_PIN);
    const python=checked(PYTHON,PYTHON_PIN);
    const raw=Buffer.from(JSON.stringify(config));
    need(raw.length>0&&raw.length<=LIMIT,'DECAM_ADMIN_START_CONFIG_LENGTH');
    return new Promise((resolve,reject)=>{
        const child=execFile(python,['-I','-S','-B',bridge],{
            cwd:protectedFolder,encoding:'utf8',timeout:65000,maxBuffer:16384,windowsHide:true,signal,
        },(error,stdout,stderr)=>{
            if(error){
                const label=stderr.trim();
                reject(Error(signal?.aborted?'DECAM_ADMIN_START_CANCELLED':
                    (/^DECAM_[A-Z0-9_]+$/.test(label)?label:'DECAM_ADMIN_START_FAILED')));
                return;
            }
            try{
                const reply=JSON.parse(stdout);
                const facts=reply.ready;
                need(!signal?.aborted&&Object.keys(reply).length===1&&facts?.imageSha256===PYTHON_PIN&&
                    typeof facts.exe==='string'&&path.normalize(facts.exe).toLowerCase()===python.toLowerCase()&&
                    Number.isSafeInteger(facts.pid)&&facts.pid>0&&facts.pid!==child.pid&&
                    facts.pid!==config.launcher.pid&&facts.pid!==config.bridge.pid&&
                    facts.session===config.launcher.session&&/^[0-9]+$/.test(facts.creationFiletime),
                    'DECAM_ADMIN_START_READY');
                resolve(facts);
            }catch(failure){reject(failure);}
        });
        child.stdin.on('error',()=>{});
        child.stdin.end(raw);
    });
}

module.exports={startController};
