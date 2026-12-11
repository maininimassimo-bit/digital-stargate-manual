'use strict';

const assert=require('node:assert/strict');
const {EventEmitter}=require('node:events');
const {PassThrough,Writable}=require('node:stream');
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');
const crypto=require('node:crypto');

const python='C:/Program Files/DSG-MARS-v12-Signer/python/python.exe';
const old=path.join('O:/BKL046-API-probe-R4-Soggetto-Comune-R18-20261208','original-parent-adapter.cjs');
const files={
    old:[old,'3b281c80edcd0db69aadbbeb7bebe9547e3d3dedaa0d365a5e5718833c63a312'],
    r2:[path.join(__dirname,'original-parent-adapter.cjs'),'baf39b4ed836641f29482d3a213be03e24da577a1098fc7a56d1789871d7411e'],
};

async function exercise(version, phase){
    const raw=fs.readFileSync(files[version][0]);
    assert.equal(crypto.createHash('sha256').update(raw).digest('hex'),files[version][1]);
    const original=new EventEmitter();
    original.pid=224;
    original.exitCode=null;
    original.signalCode=null;
    original.stdin=new PassThrough();
    original.stdout=new PassThrough();
    original.stderr=new PassThrough();
    const identity=new PassThrough();
    original.stdio=[original.stdin,original.stdout,original.stderr,identity];

    const guard=new EventEmitter();
    guard.stdout=new PassThrough();
    guard.stderr=new PassThrough();
    const primary=Object.assign(new Error('fixture: pipe interrupted'),{code:'EPIPE'});
    let writes=[];
    guard.stdin=new Writable({write(bytes,_encoding,done){
        const request=JSON.parse(bytes.toString('utf8'));
        writes.push(request.command);
        if(phase===request.command) {
            done(primary);
            return;
        }
        if(phase===request.command+'_STDOUT'||phase===request.command+'_STDERR'){
            done();
            const pipe=phase.endsWith('STDERR')?guard.stderr:guard.stdout;
            process.nextTick(()=>pipe.destroy(primary));
            return;
        }
        done();
        process.nextTick(()=>guard.stdout.write(JSON.stringify({
            status:'ORIGINAL_BOUND',creationFiletime:'1234',pid:original.pid,callerPid:process.pid,
        })+'\n'));
    }});

    const module={exports:{}};
    vm.runInThisContext('(function(module,require){'+raw.toString('utf8')+'\n})')(module,id=>{
        if(id==='node:path')return path;
        assert.equal(id,'node:child_process');
        return {spawn(executable,args){
            assert.equal(executable,python);
            assert.equal(args.at(-1),'--identity-v2');
            process.nextTick(()=>guard.stdout.write('{"status":"LEASE_READY","reservation":"fixture"}\n'));
            return guard;
        }};
    });
    let uncaught=[];
    const capture=error=>uncaught.push(error);
    process.on('uncaughtException',capture);
    try {
        const entered=module.exports.startOriginal({identityProtocol:'DSG_PARENT_IDENTITY_FD3_V2',
            python,milestone:'BKL-046',operation:'test-pipe',start(){
                process.nextTick(()=>identity.end(String(original.pid)+' 1234\n'));
                return original;
            }});
        if(phase.startsWith('BIND_ORIGINAL')){
            await assert.rejects(entered,error=>error===primary);
            assert.deepEqual(writes,['BIND_ORIGINAL']);
        } else {
            const owner=await entered;
            original.exitCode=0;
            await assert.rejects(owner.release(),error=>error===primary);
            await assert.rejects(owner.release(),error=>error===primary);
            assert.deepEqual(writes,['BIND_ORIGINAL','RELEASE']);
        }
        await new Promise(resolve=>setImmediate(resolve));
        assert.deepEqual(uncaught,version==='old'?[primary]:[]);
        return {version,phase,firstErrorPreserved:true,uncaughtStreamErrors:uncaught.length,retryWrites:0};
    } finally {process.off('uncaughtException',capture);}
}
async function main(){
    const checks=[await exercise('old','BIND_ORIGINAL')];
    for(const phase of ['BIND_ORIGINAL','RELEASE','BIND_ORIGINAL_STDOUT','RELEASE_STDERR'])
        checks.push(await exercise('r2',phase));
    console.log(JSON.stringify({schema:'BKL046_R18_COMMON_R2_PIPE_FAILURE_V1',checks,
        canonicalRegistryAccesses:0,nativeAdmissionRequested:false,pixInsightStarted:false},null,2));
}
main().catch(error=>{console.error(error);process.exitCode=1;});
