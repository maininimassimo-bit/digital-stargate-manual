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
const prior = 'O:/BKL046-API-probe-R4-Protocollo-Custodia-R18-20261208';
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
    'candidate,pin,scratch,operation,milestone,mode=sys.argv[1:]',
    'state=pathlib.Path(scratch).resolve(strict=True)',
    'assert state.name=="state" and state.parent.name.startswith("DSG-protocol-")',
    'raise SystemExit(load(candidate,pin).serve(milestone,operation,state,share_launch_custody=mode!="legacy"))',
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
    'root,body,file,pin,mode=sys.argv[1:]',
    'for name,digest in json.loads(body).items():load(str(pathlib.Path(root)/name),digest)',
    'raw=pathlib.Path(file).read_bytes()',
    'assert hashlib.sha256(raw).hexdigest()==pin',
    'methods=[n for n in ast.parse(raw).body if isinstance(n,ast.FunctionDef) and n.name=="publish_launch_identity"]',
    'assert len(methods)==1',
    'scope={}',
    'exec(compile(ast.Module(body=methods,type_ignores=[]),file,"exec"),scope)',
    'scope["publish_launch_identity"]()',
    'custody=None if mode=="legacy" else sys.modules["parent_handoff"].accept_and_confirm()',
    'for line in sys.stdin.buffer:',
    ' command=json.loads(line)',
    ' if command=="status":print(json.dumps(dict(status="BOUND")),flush=True)',
    ' elif command=="start-witness":',
    '  try:',
    '   result=custody.spawn_once(lambda:"owned marker")',
    '   print(json.dumps(dict(started=True,result=result)),flush=True)',
    '  except RuntimeError as err:',
    '   print(json.dumps(dict(started=False,reason=str(err))),flush=True)',
    ' elif command=="exit":break',
    ' else:raise ValueError("Unexpected witness command")',
].join('\n');

async function bounded(promise, interval=20000) {
    let timer;
    try {
        return await Promise.race([promise,new Promise((_,reject) => {
            timer=setTimeout(()=>reject(Error('Fixture wait expired')),interval);
        })]);
    } finally {clearTimeout(timer);}
}

async function test(mode,milestone='BKL-051') {
    const folder = fs.mkdtempSync(path.join(__dirname,'DSG-protocol-'));
    assert.equal(path.dirname(fs.realpathSync(folder)),fs.realpathSync(__dirname));
    const state = path.join(folder,'state');
    fs.mkdirSync(state);
    const lockPath = path.join(state,'host.lock');
    fs.closeSync(fs.openSync(lockPath,'wx'));
    const releaseSource = path.join(prior,'release_custody.py');
    function probe(action) {
        return JSON.parse(cp.execFileSync(python,['-I','-B','-S','-c',lockProbe,releaseSource,
            paths['release_custody.py'],lockPath,action],{windowsHide:true,encoding:'utf8'}));
    }
    const pin = probe('pin');
    const children = [];
    let parents=0;
    function spawn(code,args,options) {
        const child=cp.spawn(python,['-I','-B','-S','-c',code,...args],options);
        const item={child,errors:'',closed:new Promise(resolve=>child.once('close',(code,signal)=>resolve({code,signal})))};
        child.stderr.on('data',d=>{item.errors+=d.toString()});
        children.push(item);
        return child;
    }

    const handoff=mode==='legacy'?{}:{'./handoff.cjs':compile(path.join(__dirname,'handoff.cjs'),handoffPin,{})};
    const {startOriginal}=compile(path.join(__dirname,'original-parent-adapter.cjs'),adapterPin,{
        'node:path':path, ...handoff, 'node:child_process':{spawn(executable,args,options) {
            assert.equal(executable,python);
            const flags=mode==='legacy'?[]:['--launch-custody-v1'];
            assert.deepEqual(args,['-I','-S','-B',common,'--milestone',milestone,'--operation',operation,
                                   '--guardian','--identity-v2',...flags]);
            return spawn(fixtureGuardian,[path.join(__dirname,'coordinator.py'),guardianPin,state,operation,milestone,mode],options);
        }}
    });
    try {
        const configuredPin = mode==='wrong-lock' ? [pin[0], '0'.repeat(32)] : pin;
        const option=mode==='legacy'?{}:{launchCustody:true,lockPin:configuredPin};
        const begin = startOriginal({identityProtocol:'DSG_PARENT_IDENTITY_FD3_V2',python,milestone,
            operation,...option,start(){
                parents++;
                return spawn(fixtureParent,[prior,JSON.stringify(paths),originalParent,
                    '8040513f4aff41ea013ad90afa80486377d50342a07af2f0978167681e18b11c',mode],
                    {windowsHide:true,stdio:mode==='legacy'?['pipe','pipe','pipe','pipe']:['pipe','pipe','pipe','pipe','pipe','pipe']});
            }});
        if(mode==='wrong-lock'){
            await assert.rejects(bounded(begin),/R4_LAUNCH_HANDOFF_READY_SCOPE/);
            assert.equal(parents,0);
            await bounded(children[0].closed);
            assert(fs.existsSync(path.join(state,'active.json')));
            return 'lock mismatch refused before creating the original parent';
        }
        const {child,release,identity}=await bounded(begin);
        assert.equal(Object.hasOwn(identity,'launchCustody'),mode!=='legacy');
        assert.equal(parents,1);
        assert.equal(child,children[1].child);
        const stream=readline.createInterface({input:child.stdout})[Symbol.asyncIterator]();
        async function command(name) {
            child.stdin.write(JSON.stringify(name)+'\n');
            const line=await bounded(stream.next());
            assert(!line.done);
            return JSON.parse(line.value);
        }
        assert.deepEqual(await command('status'),{status:'BOUND'});
        if(mode==='lost-guardian'){
            children[0].child.stdin.end();
            const closed=await bounded(children[0].closed);
            assert.notEqual(closed.code,0);
            assert.equal(probe('free'),false);
            assert.deepEqual(await command('start-witness'),{started:false,reason:'R4_LAUNCH_CUSTODY_CUSTODIAN_EXITED'});
            assert.deepEqual(await command('start-witness'),{started:false,reason:'R4_LAUNCH_CUSTODY_START_CONSUMED'});
            assert.equal(probe('free'),false);
            child.stdin.end(JSON.stringify('exit')+'\n');
            assert.deepEqual(await bounded(children[1].closed),{code:0,signal:null});
            assert.equal(probe('free'),true);
            assert(fs.existsSync(path.join(state,'active.json')));
            assert(!fs.readdirSync(state).some(name=>name.endsWith('-released.json')));
            return 'verified receipt then loss before start is held without retry';
        }
        if(mode!=='legacy') assert.deepEqual(await command('start-witness'),{started:true,result:'owned marker'});
        child.stdin.end(JSON.stringify('exit')+'\n');
        assert.deepEqual(await bounded(children[1].closed),{code:0,signal:null});
        assert.equal((await bounded(release())).status,'LEASE_RELEASED');
        assert.deepEqual(await bounded(children[0].closed),{code:0,signal:null});
        assert(!fs.existsSync(path.join(state,'active.json')));
        assert(fs.readdirSync(state).some(name=>name.endsWith('-released.json')));
        if(mode==='legacy') return {milestone,wire:'original identity-v2',handoff:false,released:true};
        return {milestone,wire:'original FD3 with FD4 handoff and FD5 acknowledgement',handoff:true,released:true};
    } catch (error) {
        for(const child of children) if(child.errors) console.error(child.errors);
        throw error;
    } finally {
        for(const {child} of children) if(child.exitCode===null && child.signalCode===null) child.stdin.end();
        await bounded(Promise.all(children.map(entry=>entry.closed)));
        const safe=fs.realpathSync(folder);
        assert.equal(path.dirname(safe),fs.realpathSync(__dirname));
        assert(path.basename(safe).startsWith('DSG-protocol-'));
        fs.rmSync(safe,{recursive:true});
    }
}
async function main(){
    assert.equal(process.env.COMPUTERNAME.toUpperCase(),'DSG-SHARED');
    exact(python,runtimePin);
    const checks=[];
    for(const milestone of ['BKL-046','BKL-049','BKL-051']) checks.push(await test('legacy',milestone));
    for(const mode of ['alive','lost-guardian','wrong-lock']) checks.push(await test(mode));
    console.log(JSON.stringify({schema:'BKL046_R18_COMMON_ADAPTER_BOTH_PROTOCOLS_NTFS_V1',
        checks,guardianPin,adapterPin,canonicalRegistryAccesses:0,nativeAdmissionRequested:false,pixInsightStarted:false},null,2));
}
main().catch(error=>{console.error(error);process.exitCode=1;});
