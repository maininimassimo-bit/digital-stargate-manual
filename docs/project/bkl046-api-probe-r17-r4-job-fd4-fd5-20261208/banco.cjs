'use strict';

const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const crypto = require('node:crypto');
const readline = require('node:readline');
const cp = require('node:child_process');

const python = 'C:/Program Files/DSG-MARS-v12-Signer/python/python.exe';
const runtimePin = 'c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d';
const guardianPin = 'd8ebb704adc6bcfe72adfcc856b8a12231abd24bbb8de81e67c815a6fe3776df';
const adapterPin = 'baf39b4ed836641f29482d3a213be03e24da577a1098fc7a56d1789871d7411e'.toLowerCase();
const handoffPin = '10cc03625aae25ef9cd02f05a64bbab128a1977308bf4cfdee37642b33503049';
const common = 'K:/DigitalStarGate/pixinsight-coordination-20261114-r1/coordinator.py';
const operation = '8cafd774c62849b2f9c3193f1f82c98b';
const hash = raw => crypto.createHash('sha256').update(raw).digest('hex');
const originalParent = 'O:/dsg-shared-runtime-v3/calibration-api-probe-integration-20261117-r1/' +
    'vm-dsg-shared-candidata-python-r17-20261207/project/tools/scientific_transients/probe_parent_run.py';
const paths = {
    'release_custody.py':'4445af66551a9986cc6cf50af049b63519e9f2fdea2a7054b032e77e553750cd',
    'launch_custody.py':'2df6b003dbb269a4f37ea062892c2e210447f23f7f35aef37a7613c9760583c4',
    'parent_handoff.py':'59172d4ee1ab7450864d53ce502c5d4e976a9fa0833731a0cab56413c378e79a'
};

function exact(file, pin) {
    const raw = fs.readFileSync(file);
    assert.equal(hash(raw), pin, file);
    return raw.toString('utf8');
}
function compile(file, pin, imports) {
    const box = {exports:{}};
    vm.runInThisContext('(function(module,require){' + exact(file,pin) + '\n})')
       (box, id => {
           assert(Object.hasOwn(imports,id), id);
           return imports[id];
       });
    return box.exports;
}

const pyLoad = [
    'import hashlib,json,pathlib,sys,types',
    'def load(file,pin):',
    ' raw=pathlib.Path(file).read_bytes()',
    ' assert hashlib.sha256(raw).hexdigest()==pin',
    ' name=pathlib.Path(file).stem',
    ' module=types.ModuleType(name)',
    ' sys.modules[name]=module',
    ' exec(compile(raw,file,"exec"),module.__dict__)',
    ' return module',
].join('\n');

const fixtureGuardian = pyLoad + '\n' + [
    'candidate,pin,scratch,operation,mode,job_source,job_pin=sys.argv[1:]',
    'state=pathlib.Path(scratch).resolve(strict=True)',
    'assert state.name=="state" and state.parent.name.startswith("DSG-protocol-") and state.drive=="O:"',
    'guard=load(candidate,pin)',
    'job_api=load(job_source,job_pin)',
    'job=job_api.new_job()',
    'original_transfer=guard.transfer_launch_custody',
    'def transfer(lease,original):',
    ' packet=original_transfer(lease,original)',
    ' api=guard.LaunchHandles()',
    ' target=api.open_process(0x101040,False,original["pid"])',
    ' assert target and api.process_identity(target)==tuple(packet["parent"]) and api.alive(target)',
    ' try:',
    '  temp=api.duplicate_into(job,target,5)',
    ' finally:assert api.close_handle(target)',
    ' if mode=="alias":temp=packet["guardianHandle"]',
    ' packet["jobCustody"]=dict(protocol="DSG_PI_TEMPORARY_JOB_HANDLE_V1",handle=str(temp))',
    ' if mode=="foreign-scope":packet["operation"]="2"*32',
    ' return packet',
    'guard.transfer_launch_custody=transfer',
    'try:raise SystemExit(guard.serve("BKL-051",operation,state,share_launch_custody=True))',
    'finally:assert job_api.close(job)',
].join('\n');

const lockProbe = pyLoad + '\n' + [
    'file,pin,lock,action=sys.argv[1:]',
    'api=load(file,pin).WindowsFiles()',
    'if action=="pin":',
    ' with api.reader(pathlib.Path(lock)) as (h,_):',
    '  device,name=api.identity(h)',
    '  print(json.dumps([str(device),name.hex()]))',
    'else:',
    ' try:',
    '  h=api.open(pathlib.Path(lock),0xC0000000,0,0)',
    ' except OSError as e:',
    '  assert e.winerror==32',
    '  print(json.dumps(False))',
    ' else:',
    '  assert api.close_handle(h)',
    '  print(json.dumps(True))',
].join('\n');

const fixtureParent = pyLoad + '\n' + [
    'import ast',
    'root,body,file,pin,folder,mode=sys.argv[1:]',
    'for name,digest in json.loads(body).items():load(str(pathlib.Path(root)/name),digest)',
    'raw=pathlib.Path(file).read_bytes()',
    'assert hashlib.sha256(raw).hexdigest()==pin',
    'methods=[n for n in ast.parse(raw).body if isinstance(n,ast.FunctionDef) and n.name=="publish_launch_identity"]',
    'assert len(methods)==1',
    'scope={}',
    'exec(compile(ast.Module(body=methods,type_ignores=[]),file,"exec"),scope)',
    'scope["publish_launch_identity"]()',
    'receiver=sys.modules["parent-job"]',
    'job_api=sys.modules["job_api"]',
    'if mode=="missing-ack":',
    ' import os',
    ' fdopen=os.fdopen',
    ' class DropAck:',
    '  def __enter__(self):self.pipe=fdopen(5,"wb",buffering=0);return self',
    '  def write(self,data):return len(data)',
    '  def __exit__(self,*args):self.pipe.close()',
    ' receiver.os=types.SimpleNamespace(fdopen=lambda fd,*args,**kwargs: DropAck() if fd==5 else fdopen(fd,*args,**kwargs))',
    'custody,job=receiver.accept_and_confirm()',
    'if mode=="missing-ack":raise RuntimeError("FIXTURE_ACK_SUPPRESSED")',
    'assert json.loads(sys.stdin.buffer.readline())=="create"',
    'witness="from pathlib import Path; Path(\'effect\').touch(exist_ok=False)"',
    'info=job_api.spawn_suspended(job,[sys.executable,"-I","-S","-B","-c",witness],folder)',
    'assert job_api.member_is_bound(info.process,job) and job_api.close(job)',
    'pid,birth=custody.api.process_identity(info.process)',
    'assert pid==info.pid and custody.api.alive(info.process)',
    'print(json.dumps(dict(pid=pid,birth=birth,jobSurrendered=True)),flush=True)',
    'assert json.loads(sys.stdin.buffer.readline())=="resume"',
    'resumed=False',
    'try:',
    ' custody.require_live()',
    ' assert job_api.resume(info.thread)==1',
    ' resumed=True',
    'except RuntimeError:pass',
    'assert custody.api.wait(info.process,10000)==0',
    'assert custody.api.process_identity(info.process)==(pid,birth)',
    'print(json.dumps(dict(resumed=resumed,originalExitObserved=True)),flush=True)',
    'assert json.loads(sys.stdin.buffer.readline())=="exit"',
    'assert job_api.close(info.thread) and job_api.close(info.process)',
].join('\n');

async function bounded(promise, interval=20000) {
    let timer;
    try {
        return await Promise.race([promise,new Promise((_,reject) => {
            timer=setTimeout(()=>reject(Error('Fixture wait expired')),interval);
        })]);
    } finally {clearTimeout(timer);}
}


const guardianJobPin = 'b597c0d49dd213c405a7f379609bb29932538a4af71c6a2c472b1962cf0ff62e';
const candidateHandoffPin = '5865981d1c9b19b673780bebbf20ef569cf8c5169bcdcc242b98874c79588936';
const candidateParentPin = 'd41e4246249b312dbb0e8087deaf1ccaccd897575036e1e2043561febb47e775';

async function test(scratch, mode) {
    const folder=fs.mkdtempSync(path.join(scratch,'DSG-protocol-'));
    const state=path.join(folder,'state');
    fs.mkdirSync(state);
    const lock=path.join(state,'host.lock');
    fs.closeSync(fs.openSync(lock,'wx'));
    const pin=JSON.parse(cp.execFileSync(python,['-I','-B','-S','-c',lockProbe,path.join(__dirname,'release_custody.py'),
        paths['release_custody.py'],lock,'pin'],{windowsHide:true,encoding:'utf8'}));
    const children=[];
    function spawn(code,args,options) {
        const child=cp.spawn(python,['-I','-B','-S','-c',code,...args],options);
        const item={child,errors:'',closed:new Promise(resolve=>child.once('close',(code,signal)=>resolve({code,signal})))};
        child.stderr.on('data',d=>{item.errors+=d.toString();});
        children.push(item);
        return child;
    }
    const handoff=compile(path.join(__dirname,'handoff-job.cjs'),candidateHandoffPin,{});
    const {startOriginal}=compile(path.join(__dirname,'original-parent-adapter.cjs'),adapterPin,{
        'node:path':path, './handoff.cjs':handoff, 'node:child_process':{spawn(executable,args,options) {
            assert.equal(executable,python);
            assert.deepEqual(args,['-I','-S','-B',common,'--milestone','BKL-051','--operation',operation,
                                   '--guardian','--identity-v2','--launch-custody-v1']);
            return spawn(fixtureGuardian,[path.join(__dirname,'coordinator.py'),guardianPin,state,operation,mode,
                path.join(__dirname,'job_api.py'),guardianJobPin],options);
        }}
    });
    try {
        const begin=startOriginal({identityProtocol:'DSG_PARENT_IDENTITY_FD3_V2',python,milestone:'BKL-051',
            operation,launchCustody:true,lockPin:pin,start(){
                const parentPins={...paths,'job_api.py':guardianJobPin,'parent-job.py':candidateParentPin};
                return spawn(fixtureParent,[__dirname,JSON.stringify(parentPins),originalParent,
                    '8040513f4aff41ea013ad90afa80486377d50342a07af2f0978167681e18b11c',folder,mode],
                    {windowsHide:true,stdio:['pipe','pipe','pipe','pipe','pipe','pipe']});
            }});
        const expected={alias:/R4_LAUNCH_HANDOFF_ACK_FRAME/, 'foreign-scope':/R4_LAUNCH_HANDOFF_ORIGINAL_PACKET/,
                        'missing-ack':/R4_LAUNCH_HANDOFF_ACK_FRAME/}[mode];
        if(expected) {
            await assert.rejects(bounded(begin),expected);
            const parent=children[1];
            const parentExit=await bounded(parent.closed);
            assert.notEqual(parentExit.code,0);
            if(mode==='alias') assert.match(parent.errors,/R4_LAUNCH_HANDOFF_JOB_HANDLE_ALIAS/);
            if(mode==='missing-ack') assert.match(parent.errors,/FIXTURE_ACK_SUPPRESSED/);
            if(mode==='foreign-scope') assert.match(parent.errors,/R4_LAUNCH_HANDOFF_FRAME/);
            await bounded(children[0].closed);
            assert(!fs.existsSync(path.join(folder,'effect')));
            assert(fs.existsSync(path.join(state,'active.json')));
            assert(!fs.readdirSync(state).some(name=>name.endsWith('-released.json')));
            return {handoffAccepted:false,nativeWitnessInvoked:false,effectObserved:false,reservationRetained:true};
        }
        const {child}=await bounded(begin);
        assert.equal(child,children[1].child);
        const stream=readline.createInterface({input:child.stdout})[Symbol.asyncIterator]();
        async function command(name) {
            child.stdin.write(JSON.stringify(name)+'\n');
            const line=await bounded(stream.next());
            assert(!line.done);
            return JSON.parse(line.value);
        }
        const original=await command('create');
        assert.equal(original.jobSurrendered,true);
        assert(Number.isSafeInteger(original.pid));
        assert.match(original.birth,/^[0-9]+$/);
        assert(!fs.existsSync(path.join(folder,'effect')));
        if(mode==='guardian-lost'){
            const guardian=children[0];
            assert(guardian.child.kill());
            const status=await bounded(guardian.closed);
            assert(status.signal!==null||status.code!==0);
        }
        const exit=await command('resume');
        const live=mode==='live';
        assert.deepEqual(exit,{resumed:live,originalExitObserved:true});
        assert.equal(fs.existsSync(path.join(folder,'effect')),live);
        child.stdin.end(JSON.stringify('exit')+'\n');
        assert.deepEqual(await bounded(children[1].closed),{code:0,signal:null});
        assert(fs.existsSync(path.join(state,'active.json')));
        assert(!fs.readdirSync(state).some(name=>name.endsWith('-released.json')));
        return {handoffAccepted:true,temporaryJobReleasedBeforeResume:true,
                nativeWitnessInvoked:true,originalExitObserved:true,resumed:live,effectObserved:live,
                reservationRetained:true};
    } catch (error) {
        for(const child of children) if(child.errors) console.error(child.errors);
        throw error;
    } finally {
        for(const {child} of children) if(child.exitCode===null && child.signalCode===null) {
            child.stdio[4]?.end();
            child.stdin.end();
        }
        await bounded(Promise.all(children.map(entry=>entry.closed)));
        const safe=fs.realpathSync(folder);
        assert.equal(path.dirname(safe),fs.realpathSync(scratch));
        assert(path.basename(safe).startsWith('DSG-protocol-'));
        fs.rmSync(safe,{recursive:true});
    }
}
async function main(){
    const [report,scratchPath]=process.argv.slice(2);
    const scratch=fs.realpathSync(scratchPath);
    assert.equal(process.env.COMPUTERNAME.toUpperCase(),'DSG-SHARED');
    assert.equal(path.parse(scratch).root.toUpperCase(),'O:\\');
    exact(python,runtimePin);
    const cases={};
    for(const mode of ['live','guardian-lost','alias','foreign-scope','missing-ack']) cases[mode]=await test(scratch,mode);
    const result={schema:'BKL046_R17_GUARDIAN_JOB_FD4_FD5_REPLICA_V1',cases,guardianPin,adapterPin,
        candidateHandoffPin,candidateParentPin,canonicalRegistryAccesses:0,nativeAdmissionRequested:false,pixInsightStarted:false};
    fs.writeFileSync(report,JSON.stringify(result,null,2)+'\n',{flag:'wx'});
    console.log(JSON.stringify(result));
}
main().catch(error=>{console.error(error);process.exitCode=1;});
