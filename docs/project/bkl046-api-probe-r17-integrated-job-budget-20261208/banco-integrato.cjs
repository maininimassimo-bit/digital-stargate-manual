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
    'launch_custody.py':'2df6b003dbb269a4f37ea062892c2e210447f23f7f35aef37a7613c9760583c4'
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

const fixtureGuardian=pyLoad+'\n'+[
    'import threading,time',
    'candidate,pin,scratch,operation,mode,seconds,job_source,job_pin,anchor_source,anchor_pin=sys.argv[1:]',
    'state=pathlib.Path(scratch).resolve(strict=True)',
    'assert state.name=="state" and state.parent.name.startswith("DSG-protocol-") and state.drive=="O:"',
    'guard=load(candidate,pin)',
    'job_api=load(job_source,job_pin)',
    'budget=load(anchor_source,anchor_pin)',
    'job=job_api.new_job()',
    'latch=threading.Event()',
    'job_lock=threading.Lock()',
    'job_closed=False;expired=False;watcher=None;observer=None',
    'def close_job():',
    ' global job_closed',
    ' with job_lock:',
    '  if not job_closed:',
    '   assert job_api.close(job)',
    '   job_closed=True',
    'def run_watch():',
    ' global expired',
    ' while not latch.is_set():',
    '  try:remaining=observer.remaining_ns()',
    '  except ValueError:',
    '   expired=True',
    '   close_job()',
    '   (state.parent/"guardian-budget-expired").touch(exist_ok=False)',
    '   return',
    '  if latch.wait(min(remaining/1e9,0.1)):return',
    'original_lease=guard.Lease',
    'class BudgetLease(original_lease):',
    ' def release_after_exit(self,code):',
    '  if expired or observer is None:',
    '   raise RuntimeError("R4_JOB_EXECUTION_BUDGET_EXPIRED_KEEP_RESERVATION")',
    '  if observer.anchor.left_ns(time.monotonic_ns(),budget.utc_now())<=0:',
    '   raise RuntimeError("R4_JOB_EXECUTION_BUDGET_EXPIRED_KEEP_RESERVATION")',
    '  super().release_after_exit(code)',
    '  latch.set()',
    'guard.Lease=BudgetLease',
    'original_transfer=guard.transfer_launch_custody',
    'def transfer(lease,original):',
    ' global watcher,observer',
    ' packet=original_transfer(lease,original)',
    ' api=guard.LaunchHandles()',
    ' target=api.open_process(0x101040,False,original["pid"])',
    ' assert target and api.process_identity(target)==tuple(packet["parent"]) and api.alive(target)',
    ' try:temp=api.duplicate_into(job,target,5)',
    ' finally:assert api.close_handle(target)',
    ' anchor=budget.capture(operation=operation,reservation=packet["reservation"],guardian=tuple(packet["guardian"]),reviewed_seconds=int(seconds))',
    ' observer=budget.GuardianObserver(anchor)',
    ' watcher=threading.Thread(target=run_watch,daemon=True)',
    ' watcher.start()',
    ' wire=anchor.packet()',
    ' if mode=="changed-duration":wire["seconds"]+=1',
    ' packet["jobCustody"]=dict(protocol="DSG_PI_TEMPORARY_JOB_HANDLE_V1",handle=str(temp),budget=wire)',
    ' return packet',
    'guard.transfer_launch_custody=transfer',
    'try:raise SystemExit(guard.serve("BKL-051",operation,state,share_launch_custody=True))',
    'finally:',
    ' latch.set()',
    ' if watcher is not None:watcher.join(timeout=3);assert not watcher.is_alive()',
    ' close_job()',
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

const fixtureParent=pyLoad+'\n'+[
    'import ast,time,runpy',
    'root,body,file,pin,folder,mode,seconds=sys.argv[1:]',
    'for name,digest in json.loads(body).items():',
    ' if name=="ancora-budget.py":',
    '  mod=load(str(pathlib.Path(root)/name),digest);sys.modules["anchor_budget"]=mod',
    ' else:load(str(pathlib.Path(root)/name),digest)',
    'raw=pathlib.Path(file).read_bytes()',
    'assert hashlib.sha256(raw).hexdigest()==pin',
    'methods=[n for n in ast.parse(raw).body if isinstance(n,ast.FunctionDef) and n.name=="publish_launch_identity"]',
    'assert len(methods)==1',
    'scope={}',
    'exec(compile(ast.Module(body=methods,type_ignores=[]),file,"exec"),scope)',
    'scope["publish_launch_identity"]()',
    'receiver=sys.modules["parent-job-budget"]',
    'job_api=sys.modules["job_api"]',
    'bank=pathlib.Path(root)/"banco-budget.py"',
    'assert hashlib.sha256(bank.read_bytes()).hexdigest()=="9831374032b6f0e8694c2c236ce022ed08b159c83873e8923066c1eb06112b73"',
    'original=runpy.run_path(str(bank))["original_budget"]()',
    'if mode=="expired-on-fd4":time.sleep(int(seconds)+0.4)',
    'custody,job,anchor,budget=receiver.accept_and_confirm(reviewed_seconds=int(seconds),budget_type=original)',
    'assert budget.origin_monotonic==anchor.origin_ns/1e9',
    'assert json.loads(sys.stdin.buffer.readline())=="create"',
    'budget.require_running()',
    'witness="from pathlib import Path; Path(\'effect\').touch(exist_ok=False)"',
    'info=job_api.spawn_suspended(job,[sys.executable,"-I","-S","-B","-c",witness],folder)',
    'assert job_api.member_is_bound(info.process,job) and job_api.close(job)',
    'pid,birth=custody.api.process_identity(info.process)',
    'assert pid==info.pid and custody.api.alive(info.process)',
    'print(json.dumps(dict(pid=pid,birth=birth,jobSurrendered=True,budgetOriginMatches=True)),flush=True)',
    'assert json.loads(sys.stdin.buffer.readline())=="resume"',
    'resumed=False',
    'try:',
    ' custody.require_live()',
    ' budget.require_running()',
    ' assert job_api.resume(info.thread)==1',
    ' resumed=True',
    'except (RuntimeError,ValueError):pass',
    'assert custody.api.wait(info.process,10000)==0',
    'assert custody.api.process_identity(info.process)==(pid,birth)',
    'print(json.dumps(dict(resumed=resumed,originalExitObserved=True,exitCode=job_api.code(info.process))),flush=True)',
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



const jobPin='b597c0d49dd213c405a7f379609bb29932538a4af71c6a2c472b1962cf0ff62e', anchorPin='ffec1402b6aad6ba733eb179cc5e76624677705902f001cae5da3b2e98323d11';
const candidateHandoffPin='b980361be4415fbf91d47bbb13e680576a68598b7df4a1c4148bbf97929b9233', candidateParentPin='36815c51b2f9188a6517a31f655cbf879eee9bcd26616aed5960d5aaeda98d40';
async function pilot(scratch,mode){
    const folder=fs.mkdtempSync(path.join(scratch,'DSG-protocol-'));
    const state=path.join(folder,'state');
    fs.mkdirSync(state);
    const lock=path.join(state,'host.lock');
    fs.closeSync(fs.openSync(lock,'wx'));
    const pin=JSON.parse(cp.execFileSync(python,['-I','-B','-S','-c',lockProbe,path.join(__dirname,'release_custody.py'),
        paths['release_custody.py'],lock,'pin'],{windowsHide:true,encoding:'utf8'}));
    const children=[];
    const seconds=mode==='live'?'8':'3';
    function spawn(code,args,options){
        const child=cp.spawn(python,['-I','-B','-S','-c',code,...args],options);
        const item={child,errors:'',closed:new Promise(resolve=>child.once('close',(code,signal)=>resolve({code,signal})))};
        child.stderr.on('data',d=>{item.errors+=d.toString();});
        children.push(item);
        return child;
    }
    const candidate=compile(path.join(__dirname,'handoff-job-budget.cjs'),candidateHandoffPin,{'node:crypto':crypto});
    const {startOriginal}=compile(path.join(__dirname,'original-parent-adapter.cjs'),adapterPin,{
        'node:path':path, './handoff.cjs':candidate, 'node:child_process':{spawn(exe,args,options){
            assert.equal(exe,python);
            assert.deepEqual(args,['-I','-S','-B',common,'--milestone','BKL-051','--operation',operation,
                                   '--guardian','--identity-v2','--launch-custody-v1']);
            return spawn(fixtureGuardian,[path.join(__dirname,'coordinator.py'),guardianPin,state,operation,mode,seconds,
                path.join(__dirname,'job_api.py'),jobPin,path.join(__dirname,'ancora-budget.py'),anchorPin],options);
        }}
    });
    try {
        const begin=startOriginal({identityProtocol:'DSG_PARENT_IDENTITY_FD3_V2',python,milestone:'BKL-051',
            operation,launchCustody:true,lockPin:pin,start(){
                const parentPins={...paths,'job_api.py':jobPin,'ancora-budget.py':anchorPin,'parent-job-budget.py':candidateParentPin};
                return spawn(fixtureParent,[__dirname,JSON.stringify(parentPins),originalParent,
                    '8040513f4aff41ea013ad90afa80486377d50342a07af2f0978167681e18b11c',folder,mode,seconds],
                    {windowsHide:true,stdio:['pipe','pipe','pipe','pipe','pipe','pipe']});
            }});
        const held=()=>fs.existsSync(path.join(state,'active.json'))&&
            !fs.readdirSync(state).some(name=>name.endsWith('-released.json'));
        if(mode==='expired-on-fd4'||mode==='changed-duration'){
            await assert.rejects(bounded(begin),/R4_LAUNCH_HANDOFF_ACK_FRAME/);
            const parent=children[1];
            assert.notEqual((await bounded(parent.closed)).code,0);
            assert.match(parent.errors,mode==='expired-on-fd4'?/EXPIRED_BEFORE_PARENT/:/REVIEWED_DURATION/);
            await bounded(children[0].closed);
            assert(held()&&!fs.existsSync(path.join(folder,'effect')));
            return {handoffAccepted:false,witnessCreated:false,reservationRetained:true};
        }
        const {child,release}=await bounded(begin);
        const stream=readline.createInterface({input:child.stdout})[Symbol.asyncIterator]();
        async function command(name){
            child.stdin.write(JSON.stringify(name)+'\n');
            const line=await bounded(stream.next());
            assert(!line.done);
            return JSON.parse(line.value);
        }
        const witness=await command('create');
        assert.equal(witness.jobSurrendered,true);
        assert.equal(witness.budgetOriginMatches,true);
        const expired=mode==='expired-after-create';
        if(expired){
            const until=Date.now()+10000;
            while(!fs.existsSync(path.join(folder,'guardian-budget-expired'))){
                assert(Date.now()<until,'Guardian did not revoke expired job');
                await new Promise(resolve=>setTimeout(resolve,20));
            }
        }
        const exited=await command('resume');
        assert.deepEqual(exited,{resumed:!expired,originalExitObserved:true,exitCode:0});
        child.stdin.end(JSON.stringify('exit')+'\n');
        assert.deepEqual(await bounded(children[1].closed),{code:0,signal:null});
        if(expired) {
            await assert.rejects(bounded(release()),/R4_JOB_EXECUTION_BUDGET_EXPIRED_KEEP_RESERVATION/);
            assert(held()&&!fs.existsSync(path.join(folder,'effect')));
        } else {
            assert.equal((await bounded(release())).status,'LEASE_RELEASED');
            assert(!held()&&fs.existsSync(path.join(folder,'effect')));
        }
        await bounded(children[0].closed);
        return {handoffAccepted:true,witnessCreated:true,sharedOriginVerified:true,witnessResumed:!expired,
                sameOriginalExitVerified:true,releaseAcknowledged:!expired,reservationRetained:expired,effectObserved:!expired};
    } catch (error) {
        for(const child of children) if(child.errors) console.error(child.errors);
        throw error;
    } finally {
        for(const {child} of children) if(child.exitCode===null && child.signalCode===null){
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
    const [report,scratchArg]=process.argv.slice(2);
    const scratch=fs.realpathSync(scratchArg);
    assert.equal(process.env.COMPUTERNAME.toUpperCase(),'DSG-SHARED');
    assert.equal(path.parse(scratch).root.toUpperCase(),'O:\\');
    exact(python,runtimePin);
    const cases={};
    for (const mode of ['live','expired-on-fd4','expired-after-create','changed-duration'])
        cases[mode]=await pilot(scratch,mode);
    const result={schema:'BKL046_R17_INTEGRATED_JOB_BUDGET_HANDOFF_REPLICA_V1',cases,guardianPin,adapterPin,
        candidateHandoffPin,candidateParentPin,anchorPin,canonicalRegistryAccesses:0,nativeAdmissionRequested:false,pixInsightStarted:false};
    fs.writeFileSync(report,JSON.stringify(result,null,2)+'\n',{flag:'wx'});
    console.log(JSON.stringify(result));
}
main().catch(error=>{console.error(error);process.exitCode=1;});
