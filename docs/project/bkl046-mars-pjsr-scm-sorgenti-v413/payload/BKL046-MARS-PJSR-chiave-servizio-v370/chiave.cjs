'use strict';

const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const {spawnSync}=require('node:child_process');

const PIN='eaab417a9b3a6d2bd3164d6d7e3236c9ca25deeb197ed5cba0c7fa265b77d49f';
const pyPin='c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d';
const hash=raw=>crypto.createHash('sha256').update(raw).digest('hex');
const hex=/^[a-f0-9]{64}$/;
function need(ok,error){if(!ok)throw Error(error);}
function publicSha(key){
    return hash(crypto.createPublicKey(key).export({format:'der',type:'spki'}));
}

function bindKeyCustody({python,sid,publicKeySha256}){
    need(path.isAbsolute(python)&&hash(fs.readFileSync(python))===pyPin&&
         typeof sid==='string'&&/^S-1-(?:5-21-(?:\d+-){3}\d+|5-80-(?:\d+-){4}\d+)$/.test(sid)&&
         hex.test(publicKeySha256),'PJSR_KEY_CONFIGURATION');
    const script=path.join(__dirname,'custodia_dpapi.py');
    const raw=fs.readFileSync(script);
    need(hash(raw)===PIN,'PJSR_KEY_eaab417a9b3a6d2bd3164d6d7e3236c9ca25deeb197ed5cba0c7fa265b77d49f');
    const boot='import base64,sys; p=sys.argv[1]; b=base64.b64decode(sys.argv[2],validate=True); sys.argv=[p,*sys.argv[3:]]; __file__=p; exec(compile(b,p,"exec"))';
    const args=['-I','-S','-B','-c',boot,script,raw.toString('base64')];
    function use(mode,input){
        need(Buffer.isBuffer(input)&&0<input.length&&input.length<=32768,'PJSR_KEY_INPUT');
        const result=spawnSync(python,[...args,mode,sid,publicKeySha256],{
            input,timeout:6000,maxBuffer:49152,windowsHide:true,shell:false
        });
        if(result.error||result.status!==0) {
            result.stdout?.fill(0);
            const code=result.stderr?.toString('ascii').trim();
            throw Error(code&&/^PJSR_KEY_[A-Z_]{1,60}$/.test(code)?code:'PJSR_KEY_CHILD');
        }
        if(!result.stdout.length||result.stdout.length>32768) {
            result.stdout.fill(0);
            throw Error('PJSR_KEY_RESULT');
        }
        return result.stdout;
    }
    return Object.freeze({
        seal(privateKey){
            need(privateKey?.asymmetricKeyType==='ed25519'&&privateKey.type==='private'&&publicSha(privateKey)===publicKeySha256,
                 'PJSR_KEY_IDENTITY');
            const buffer=privateKey.export({format:'der',type:'pkcs8'});
            try{return use('PROTECT',buffer);}
            finally{buffer.fill(0);}
        },
        open(blob,blobSha256){
            need(hex.test(blobSha256)&&Buffer.isBuffer(blob)&&hash(blob)===blobSha256,'PJSR_KEY_BLOB_PIN');
            const rawKey=use('UNPROTECT',blob);
            try{
                const key=crypto.createPrivateKey({key:rawKey,type:'pkcs8',format:'der'});
                need(key.asymmetricKeyType==='ed25519'&&publicSha(key)===publicKeySha256,'PJSR_KEY_IDENTITY');
                return key;
            }finally{rawKey.fill(0);}
        }
    });
}

module.exports={bindKeyCustody};
