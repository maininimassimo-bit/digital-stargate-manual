'use strict';

const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const {spawn,spawnSync}=require('node:child_process');
const {once}=require('node:events');
const {OPERATION,inspectInstalled,loadAdapter,runBound}=
    require('../BKL046-MARS-DECam-Custodia-Senza-Handle-20261209/operatore.cjs');
const python=process.argv[2];
const hash=bytes=>crypto.createHash('sha256').update(bytes).digest('hex');
const args=['-I','-S','-B'];
const current='K:/DigitalStarGate/pixinsight-coordination-20261114-r1/CURRENT.json';
const active=path.join(path.dirname(current),'state','active.json');
const guardianEntry=path.join(__dirname,'..','BKL046-MARS-DECam-R4-Firmato-Differenziale-20261209','evidenza.py');
const replicaReader=path.join(__dirname,'..','BKL046-MARS-DECam-Lettura-FD3-Operativa-20261210','testimone.py');
const holder=fs.mkdtempSync('O:/decam-r4-firmato-bootstrap-');
const replica=path.join(holder,'replica');
const subject=path.join(holder,'subject.json');
const manifest=hash(fs.readFileSync(path.join(__dirname,'manifest-candidato.json')));
const nonce=()=>crypto.randomBytes(16).toString('hex');
const subjectData={schema:'DECAM_ORION_NATIVE_LAUNCHER_SUBJECT_V4',operation:OPERATION,host:'DSG-SHARED',
    launcherComplete:true,slot:221,launcherSha256:manifest,observerKeySha256:'a'.repeat(64),
    observerManifestSha256:'b'.repeat(64)};
const raw=Buffer.from(JSON.stringify(Object.fromEntries(Object.entries(subjectData).sort())));
fs.writeFileSync(subject,raw,{flag:'wx'});

async function main(){
    const before=fs.readFileSync(current);
    assert(!fs.existsSync(active));
    let guardian,guardDone,parent,parentDone,stderr='',bound=null,awardCalls=0,releaseCalls=0;
    const startOriginal=loadAdapter(inspectInstalled(python),(file,parameters,options)=>{
        assert.equal(file,python);
        assert.equal(parameters.at(-2),'--guardian');
        guardian=spawn(python,[...args,guardianEntry,'guardian',replica],options);
        guardDone=once(guardian,'close');
        const write=guardian.stdin.write.bind(guardian.stdin);
        guardian.stdin.write=(value,...rest)=>{
            if(JSON.parse(value).command==='RELEASE')releaseCalls++;
            return write(value,...rest);
        };
        return guardian;
    });
    try {
        await assert.rejects(runBound({startOriginal,python,subjectSha256:'0'.repeat(64),
            authorizeAcquire:()=>({action:'ACQUIRE',claimSha256:'7'.repeat(64),sessionNonce:nonce()}),
            spawnParent(){
                parent=spawn(python,[...args,path.join(__dirname,'bootstrap.py'),'run',subject,hash(raw)],
                    {stdio:['pipe','pipe','pipe','pipe'],windowsHide:true});
                parentDone=once(parent,'close');
                parent.stderr.on('data',data=>{stderr=(stderr+data.toString()).slice(-8192);});
                return parent;
            },
            collectBound(ack){
                const data={ack,request:'v4-bootstrap-'+nonce(),nonce:nonce(),reviewed_ui:{slot:221},
                    invocations:{original:'bootstrap-a',gradientOnly:'bootstrap-b',gradientAndSources:'bootstrap-c'}};
                const read=spawnSync(python,[...args,replicaReader,'collect',replica],
                    {input:JSON.stringify(data),timeout:5000,maxBuffer:16384});
                assert.equal(read.status,0,read.stderr.toString());
                bound=JSON.parse(read.stdout);
                assert.equal(bound.scope.originalParentPid,parent.pid);
                return bound;
            },
            attachBound(){return ()=>{awardCalls++;return null;};}
        }),/DECAM_FD3_PARENT_EXIT_RETAINED/);
        assert.match(stderr,/DECAM_FD3_HANDOFF_SUBJECT/);
        assert(bound);
        assert.equal(releaseCalls,0);
        assert.equal(awardCalls,0);
        const acquired=fs.readFileSync(path.join(replica,'active.json'));
        const original=fs.readFileSync(path.join(replica,bound.scope.reservation+'-original.json'));
        assert.equal(hash(acquired),bound.grant.activeSha256);
        assert.equal(hash(original),bound.grant.originalSha256);
        assert(!fs.existsSync(path.join(replica,bound.scope.reservation+'-released.json')));
        assert(!fs.existsSync(active));
        assert(fs.readFileSync(current).equals(before));
        console.log(JSON.stringify({actualBootstrapFd3Bound:true,subjectHandoffRejected:true,replicaReservationHeld:true,
            releaseCalls,awardCalls,canonicalAdmissionRequested:false,pixInsightStarted:false},null,2));
    } finally {
        if(parent&&parent.exitCode===null&&parent.signalCode===null)parent.stdin.end();
        if(parentDone)await parentDone.catch(()=>{});
        if(guardian&&guardian.exitCode===null&&guardian.signalCode===null)guardian.stdin.end();
        if(guardDone)await guardDone.catch(()=>{});
        if(fs.existsSync(replica)){
            for(const leaf of fs.readdirSync(replica))fs.unlinkSync(path.join(replica,leaf));
            fs.rmdirSync(replica);
        }
        fs.unlinkSync(subject);
        fs.rmdirSync(holder);
    }
}

main().catch(error=>{console.error(error);process.exitCode=1;});
