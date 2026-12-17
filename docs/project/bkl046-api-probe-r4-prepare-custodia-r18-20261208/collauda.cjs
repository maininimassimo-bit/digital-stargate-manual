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
    'assert state.name=="state" and state.parent.name.startswith("DSG-custody-")',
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

async function test(operation,descriptorPin, mode) {
    const data=JSON.parse(exact(path.join(candidate,'candidate-descriptor-'+operation+'.json'),descriptorPin));
    assert.equal(data.scope.operationRef,operation);
    function pinned(file) {
        const row=data.rows.find(item=>item.path===file);
        assert(row,file);
        return Buffer.from(exact(file,row.sha256),'utf8');
    }
    const work='O:/dsg-shared-runtime-v3';
    const folder=fs.mkdtempSync(path.join(work,'DSG-custody-'));
    assert.equal(path.dirname(fs.realpathSync(folder)),fs.realpathSync(work));
    fs.mkdirSync(path.join(folder,'native-api-probe-operations'));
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
        child.stderr.on('data',d=>{
            item.errors+=d.toString();
            if (process.env.DSG_FIXTURE_DIAGNOSTICS==='1') process.stderr.write(d);
        });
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
                const fixture=path.join(__dirname,'padre-prova.py');
                exact(fixture,'c9de0f0e2df0df75cd10507cf8dd629e7337184a8adc24ba0453390ecfdaa220');
                return spawn('import runpy; runpy.run_path(__import__("sys").argv.pop(1),run_name="__main__")',
                             [fixture,folder,...args.slice(4)],{windowsHide:true,stdio:['pipe','pipe','pipe','pipe','pipe','pipe'],
                             env:{...process.env,DSG_FIXTURE_ENTRY_SHA256:hash(args[4])}});
            }}));
        assert.equal(parents,1);
        assert.equal(original.child,children[1].child);
        const {OriginalParentChannel}=compile(data.modules.channel,data.rows.find(r=>r.path===data.modules.channel).sha256,
                                             {'node:vm':vm});
        const parser=compile(data.modules.parser,data.rows.find(r=>r.path===data.modules.parser).sha256,
                             {'node:vm':vm}).makeParser(pinned,crypto);
        const channel=new OriginalParentChannel(original.child,data.scope,parser);
        const initial=await bounded(channel.request('status'));
        assert.equal(initial.result.state,'AWAIT_ORIGINAL_PREPARATION');
        assert.equal(initial.result.prepareAttempted,false);
        const activePath=path.join(state,'active.json');
        if (mode==='changed'){
            const active=JSON.parse(fs.readFileSync(activePath));
            active.coordinatorPid+=1;
            fs.writeFileSync(activePath,JSON.stringify(active));
        }
        let response=await channel.request('prepare',null,{timeoutMilliseconds:1});
        assert.equal(response.status,'WAIT_SAME_ORIGINAL_RESPONSE');
        const deadline=Date.now()+(mode==='changed' ? 30000 : 600000);
        if(mode==='changed'){
            while(!children[1].errors.includes('OWN_ADMISSION_HANDOFF_CHANGED') && Date.now()<deadline){
                response=await channel.waitResponse({timeoutMilliseconds:500});
                assert.equal(response.status,'WAIT_SAME_ORIGINAL_RESPONSE');
            }
            assert(children[1].errors.includes('OWN_ADMISSION_HANDOFF_CHANGED'),children[1].errors);
            const root=path.join(folder,'native-api-probe-operations',operation);
            assert(!fs.existsSync(root));
            assert(fs.existsSync(activePath));
            assert.equal(channel.commands.length,2);
            assert.equal(probe('free'),false);
            return {operation,descriptorPin,changedBindingRejected:true,outputDirectoryAbsent:true,
                isolatedReservationRetained:true,nativeStartSent:false};
        }
        while(response.status==='WAIT_SAME_ORIGINAL_RESPONSE' && Date.now()<deadline){
            response=await channel.waitResponse({timeoutMilliseconds:5000});
            if(children[1].errors.includes('COMPLETE_HEADER_PARENT_RETAINED_NO_RETRY')) throw Error(children[1].errors);
        }
        assert.equal(response.command,'prepare');
        assert.equal(response.sequence,2);
        assert.equal(response.result.state,'PREPARED');
        assert.equal(response.result.prepareAttempted,true);
        assert.equal(response.result.startAttempted,false);
        assert.equal(response.parentExit0Eligible,false);
        assert.equal(response.scientificAcceptance,false);
        assert.equal(channel.commands.length,2);
        assert.equal(channel.frames.length,2);
        assert.equal(probe('free'),false);
  const root = path.join(folder, 'native-api-probe-operations', data.scope.operationRef);
  const files = fs.readdirSync(root);
  assert.equal(files.length,78);
  const index = JSON.parse(fs.readFileSync(path.join(root, 'external-source-index.json')));
  const allowed = ['coordinator.py','original-parent-adapter.cjs','MANIFEST-R4.json','ARB-R4.md','RQ-R4.md'];
  assert.equal(index.length, 8);
  const reservation = original.identity.launchCustody.reservation;
  const leaseNames = new Set(['active.json', reservation + '-acquired.json', reservation + '-original.json']);
  for (const [i, row] of index.entries()) {
    const leaf = path.basename(row.path);
    if (i < 5) {
      assert(allowed.includes(leaf));
      assert.equal(path.resolve(row.path), path.resolve(path.dirname(common), leaf));
      const name = 'external-source-' + String(i).padStart(4,'0') + '.bin';
      assert.equal(hash(fs.readFileSync(path.join(root, name))), row.sha256);
      assert.equal(hash(fs.readFileSync(path.join(path.dirname(common),leaf))), row.sha256);
    } else {
      assert(leaseNames.delete(leaf));
      assert.equal(path.resolve(row.path), path.resolve(state, leaf));
      const original = fs.readFileSync(path.join(state, leaf));
      assert.equal(original.length, row.byteLength);
      assert.equal(hash(original), row.sha256);
      assert.deepEqual(fs.readFileSync(path.join(root, 'own-binding-' + leaf)), original);
      assert.throws(() => {
        const handle = fs.openSync(path.join(state, leaf), 'r+');
        fs.closeSync(handle);
      }, error => ['EBUSY','EACCES','EPERM'].includes(error.code));
    }
  }
  assert.equal(leaseNames.size, 0);
  assert.throws(() => {
    const handle = fs.openSync(path.join(root, 'entry.js'), 'r+');
    fs.closeSync(handle);
  }, error => ['EBUSY','EACCES','EPERM'].includes(error.code));
  assert(files.includes('event-000001.json'));
  assert.equal(JSON.parse(fs.readFileSync(path.join(root,'event-000001.json'))).event, 'prepared');
  assert(!fs.existsSync(path.join(state, reservation+'-released.json')));
  assert.equal(channel.child,original.child);
        return {operation,descriptorPin,verifiedStartupHandoff:true,sameOriginalPrepareAfterTimeout:true,
            preparedFiles:files.length,staticInstalledCoordinatorSourcesVerified:5,scratchLeaseRecordsVerified:3,
            scratchWriteConflictsChecked:4,isolatedReservationRetained:true,nativeStartSent:false};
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
        assert.equal(path.dirname(safe),fs.realpathSync(work));
        assert(path.basename(safe).startsWith('DSG-custody-'));
        fs.rmSync(safe,{recursive:true});
    }
}
async function main(){
    assert.equal(process.env.COMPUTERNAME.toUpperCase(),'DSG-SHARED');
    exact(python,runtimePin);
    const checks=[];
    const entry=subjects.find(([operation])=>operation===process.argv[2]) || subjects[0];
    const mode=process.argv[3] || 'positive';
    assert(['positive','changed'].includes(mode));
    checks.push(await test(entry[0],entry[1],mode));
    console.log(JSON.stringify({schema:'BKL046_API_PROBE_R4_R18_BOOTSTRAP_PREPARE_NTFS_V1',
        checks,guardianPin,adapterPin,canonicalRegistryAccesses:0,nativeAdmissionRequested:false,pixInsightStarted:false},null,2));
}
main().catch(error=>{console.error(error);process.exitCode=1;});
