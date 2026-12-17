'use strict';

const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const crypto = require('node:crypto');

const cp = require('node:child_process');

const python = 'C:/Program Files/DSG-MARS-v12-Signer/python/python.exe';
const runtimePin = 'c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d';
const guardianPin = 'd8ebb704adc6bcfe72adfcc856b8a12231abd24bbb8de81e67c815a6fe3776df';
const adapterPin = '5823caca7445efaff4475b40991f313296e6448dbA28ac29b3d444e15404bea7'.toLowerCase();
const handoffPin = '10cc03625aae25ef9cd02f05a64bbab128a1977308bf4cfdee37642b33503049';
const common = 'K:/DigitalStarGate/pixinsight-coordination-20261114-r1/coordinator.py';
const protocolRoot = 'O:/BKL046-API-probe-R4-Protocollo-Custodia-R18-20261208';
const candidate = 'O:/dsg-shared-runtime-v3/calibration-api-probe-integration-20261117-r1/' +
    'vm-dsg-shared-candidata-python-custodia-r18-20261208';
const subjects = [
    ['fc12570cd8699e707a83ef12629399c3','487681b0ea9e84aa4cb6ba0ad51338141cb2e3fa4068cf3e267fc9b1e32c717f'],
    ['b169697263b98e8d9e698d3d957cc1bc','fab8fa8aee64ce7054b3322bb5cc48c2b2dd3b4c028806910efdc3383e2cff91'],
];
const hash = raw => crypto.createHash('sha256').update(raw).digest('hex');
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
    'candidate,pin,scratch,operation=sys.argv[1:]',
    'state=pathlib.Path(scratch).resolve(strict=True)',
    'assert state.name=="state" and state.parent.name.startswith("DSG-protocol-")',
    'raise SystemExit(load(candidate,pin).serve("BKL-051",operation,state,share_launch_custody=True))',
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

async function bounded(promise, interval=20000) {
    let timer;
    try {
        return await Promise.race([promise,new Promise((_,reject) => {
            timer=setTimeout(()=>reject(Error('Fixture wait expired')),interval);
        })]);
    } finally {clearTimeout(timer);}
}

async function test(operation,descriptorPin) {
    const data=JSON.parse(exact(path.join(candidate,'candidate-descriptor-'+operation+'.json'),descriptorPin));
    assert.equal(data.scope.operationRef,operation);
    function pinned(file) {
        const row=data.rows.find(item=>item.path===file);
        assert(row,file);
        return Buffer.from(exact(file,row.sha256),'utf8');
    }
    const folder = fs.mkdtempSync(path.join(__dirname,'DSG-protocol-'));
    assert.equal(path.dirname(fs.realpathSync(folder)),fs.realpathSync(__dirname));
    const state = path.join(folder,'state');
    fs.mkdirSync(state);
    const lockPath = path.join(state,'host.lock');
    fs.closeSync(fs.openSync(lockPath,'wx'));
    const releaseSource = path.join(protocolRoot,'release_custody.py');
    function probe(action) {
        return JSON.parse(cp.execFileSync(python,['-I','-B','-S','-c',lockProbe,releaseSource,
            paths['release_custody.py'],lockPath,action],{windowsHide:true,encoding:'utf8'}));
    }
    const pin = probe('pin');
    const children = [];
    let parents=0;
    function spawn(code,args,options) {
        const child=cp.spawn(python,['-I','-S','-B','-c',code,...args],options);
        const item={child,errors:'',closed:new Promise(resolve=>child.once('close',(code,signal)=>resolve({code,signal})))};
        child.stderr.on('data',d=>{item.errors+=d.toString()});
        children.push(item);
        return child;
    }

    const handoff=compile(path.join(protocolRoot,'handoff.cjs'),handoffPin,{});
    const {startOriginal}=compile(path.join(protocolRoot,'original-parent-adapter-candidate.cjs'),adapterPin,{
        'node:path':path, './handoff.cjs':handoff, 'node:child_process':{spawn(executable,args,options) {
            assert.equal(executable,python);
            assert.deepEqual(args,['-I','-S','-B',common,'--milestone','BKL-051','--operation',operation,
                                   '--guardian','--identity-v2','--launch-custody-v1']);
            return spawn(fixtureGuardian,[path.join(protocolRoot,'guardian-with-handoff.py'),guardianPin,state,operation],options);
        }}
    });
    try {
        const original=await bounded(startOriginal({identityProtocol:'DSG_PARENT_IDENTITY_FD3_V2',
            python,milestone:'BKL-051',operation,lockPin:pin,start(){
                parents++;
                const args=data.invocation.argv;
                assert.deepEqual(args.slice(0,4),['-I','-S','-B','-c']);
                assert.equal(data.invocation.executable,python);
                return spawn(args[4],args.slice(5),{windowsHide:true,stdio:['pipe','pipe','pipe','pipe','pipe','pipe']});
            }}));
        assert.equal(parents,1);
        assert.equal(original.child,children[1].child);
        const {OriginalParentChannel}=compile(data.modules.channel,data.rows.find(r=>r.path===data.modules.channel).sha256,
                                             {'node:vm':vm});
        const parser=compile(data.modules.parser,data.rows.find(r=>r.path===data.modules.parser).sha256,
                             {'node:vm':vm}).makeParser(pinned,crypto);
        const channel=new OriginalParentChannel(original.child,data.scope,parser);
        for(const sequence of [1,2]){
            const response=await bounded(channel.request('status'));
            assert.equal(response.sequence,sequence);
            assert.equal(response.result.state,'AWAIT_ORIGINAL_PREPARATION');
            assert.equal(response.result.prepareAttempted,false);
            assert.equal(response.parentExit0Eligible,false);
        }
        assert.equal(channel.child,original.child);
        assert.equal(channel.commands.length,2);
        assert.equal(probe('free'),false);
        assert(fs.existsSync(path.join(state,'active.json')));
        assert(!fs.readdirSync(state).some(name=>name.endsWith('-released.json')));
        return {operation,descriptorPin,verifiedStartupHandoff:true,originalBootstrapInvoked:true,statusFrames:2,
            productionPrepareSent:false,nativeStartSent:false,isolatedReservationRetained:true};
    } catch (error) {
        for(const child of children) if(child.errors) console.error(child.errors);
        throw error;
    } finally {
        for(const [index,{child}] of children.entries()){
            if(child.exitCode!==null || child.signalCode!==null) continue;
            if(index===0) child.stdin.end();
            else child.kill();
        }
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
    for(const [operation,pin] of subjects) checks.push(await test(operation,pin));
    console.log(JSON.stringify({schema:'BKL046_API_PROBE_R4_R18_BOOTSTRAP_STARTUP_NTFS_V1',
        checks,guardianPin,adapterPin,canonicalRegistryAccesses:0,nativeAdmissionRequested:false,pixInsightStarted:false},null,2));
}
main().catch(error=>{console.error(error);process.exitCode=1;});
