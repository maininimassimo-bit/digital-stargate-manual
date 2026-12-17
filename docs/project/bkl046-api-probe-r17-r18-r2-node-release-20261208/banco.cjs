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
    'import builtins',
    'candidate,pin,scratch,operation,mode=sys.argv[1:]',
    'state=pathlib.Path(scratch).resolve(strict=True)',
    'assert state.name=="state" and state.parent.name.startswith("DSG-protocol-") and state.drive=="O:"',
    'module=load(candidate,pin)',
    'if mode=="response-lost":',
    ' def result(value, *, flush):',
    '  if json.loads(value).get("status")=="LEASE_RELEASED":',
    '   raise BrokenPipeError("FIXTURE_RELEASE_ACK_DROPPED")',
    '  builtins.print(value,flush=flush)',
    ' module.print=result',
    'if mode=="disposition-failed":',
    ' def refuse(self,handle):raise OSError("FIXTURE_ACTIVE_DISPOSITION_FAILED")',
    ' module.WindowsFiles.delete_on_close=refuse',
    'raise SystemExit(module.serve("BKL-051",operation,state,share_launch_custody=True))',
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
    'root,body,file,pin=sys.argv[1:]',
    'for name,digest in json.loads(body).items():load(str(pathlib.Path(root)/name),digest)',
    'raw=pathlib.Path(file).read_bytes()',
    'assert hashlib.sha256(raw).hexdigest()==pin',
    'methods=[n for n in ast.parse(raw).body if isinstance(n,ast.FunctionDef) and n.name=="publish_launch_identity"]',
    'assert len(methods)==1',
    'scope={}',
    'exec(compile(ast.Module(body=methods,type_ignores=[]),file,"exec"),scope)',
    'scope["publish_launch_identity"]()',
    'custody=sys.modules["parent_handoff"].accept_and_confirm()',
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


const commonRoot = common.slice(0, -'coordinator.py'.length);
const ownerPin = '2e45627eaa6aed8bdba97fd9e01c75099a933d10307040432fb983ab7b2a5167';

async function test(scratch, mode) {
    const folder = fs.mkdtempSync(path.join(scratch, 'DSG-protocol-'));
    const state = path.join(folder, 'state');
    fs.mkdirSync(state);
    const lockPath = path.join(state, 'host.lock');
    fs.closeSync(fs.openSync(lockPath, 'wx'));
    const pin = JSON.parse(cp.execFileSync(python, ['-I', '-B', '-S', '-c', lockProbe,
        path.join(__dirname, 'release_custody.py'), paths['release_custody.py'], lockPath, 'pin'],
        {windowsHide:true, encoding:'utf8'}));
    const children = [];
    let releaseWrites = 0;
    let activeReads = 0;
    let receiptReads = 0;
    let bindings = 0;
    let onGuardian;

    function spawn(code, args, settings) {
        const child = cp.spawn(python, ['-I','-B','-S','-c',code,...args], settings);
        const item = {child, errors:'',
            closed:new Promise(resolve => child.once('close',(code,signal)=>resolve({code,signal})))};
        child.stderr.on('data', data => {item.errors += data.toString();});
        children.push(item);
        return child;
    }

    const handoff = compile(path.join(__dirname, 'handoff.cjs'), handoffPin, {});
    const adapter = compile(path.join(__dirname, 'original-parent-adapter.cjs'), adapterPin, {
        'node:path':path, './handoff.cjs':handoff, 'node:child_process':{spawn(executable,args,settings) {
            assert.equal(executable,python);
            assert.deepEqual(args,['-I','-S','-B',common,'--milestone','BKL-051','--operation',operation,
                                   '--guardian','--identity-v2','--launch-custody-v1']);
            const child = spawn(fixtureGuardian, [path.join(__dirname,'coordinator.py'),guardianPin,state,operation,mode],settings);
            const originalWrite = child.stdin.write;
            child.stdin.write = function(data, ...options) {
                if (JSON.parse(data.toString()).command === 'RELEASE') releaseWrites++;
                return originalWrite.call(this,data,...options);
            };
            onGuardian(child);
            return child;
        }}
    });
    const {OwnedCommonAdmission} = compile(path.join(__dirname,'probe_common_owner_r3.cjs'),ownerPin,{});
    const host = {cp,crypto,require,fs:{readFileSync(file) {
        if (file === commonRoot+'state/active.json') {
            activeReads++;
            return fs.readFileSync(path.join(state,'active.json'));
        }
        const leaf = file.slice((commonRoot+'state/').length);
        assert.equal(file, commonRoot+'state/'+leaf);
        assert.match(leaf,/^[a-f0-9-]{36}-released\.json$/);
        receiptReads++;
        return fs.readFileSync(path.join(state,leaf));
    }}};
    const owner = new OwnedCommonAdmission(host,operation,(requested,capture)=>{
        assert.equal(requested,operation);
        bindings++;
        onGuardian = capture;
        return args => adapter.startOriginal({...args,launchCustody:true,lockPin:pin});
    });

    try {
        const reservation = await bounded(owner.start('DSG_PARENT_IDENTITY_FD3_V2',()=>
            spawn(fixtureParent,[__dirname,JSON.stringify(paths),originalParent,
                '8040513f4aff41ea013ad90afa80486377d50342a07af2f0978167681e18b11c'],
                {windowsHide:true,stdio:['pipe','pipe','pipe','pipe','pipe','pipe']})));
        const child = reservation.child;
        assert.equal(child,children[1].child);
        const transport = {
            child, streams:[child.stdin,child.stdout,child.stderr], pending:null, failed:false,
            closed:null, custody(){assert.equal(this.child,child);},
            lastResponse:{protocol:'DSG_CAL_API_PARENT_RESPONSE_V1',scope:{operationRef:operation},
                command:'exit',parentExit0Eligible:true,scientificAcceptance:false,
                result:{state:'COMPLETED_FILES_RELEASED',normalParentZeroEligible:true}}
        };
        // The formal scientific result is a fixture. The child, adapter,
        // handoff, guardian, release request and acknowledgement are real.
        owner.attachTransport(transport);
        child.stdin.end(JSON.stringify('exit')+'\n');
        transport.closed = await bounded(children[1].closed);
        assert.deepEqual(transport.closed,{code:0,signal:null});
        const receipt = owner.coordinationRecord.reservation+'-released.json';
        let outcome;
        if (mode === 'valid') {
            outcome = (await bounded(owner.release())).status;
            assert.equal(outcome,'LEASE_RELEASED');
        } else {
            await assert.rejects(bounded(owner.release()), error=>{
                outcome = error.message;
                return /UNEXPECTED_GUARDIAN_EXIT|GUARDIAN_EXIT/.test(outcome);
            });
            assert.equal(owner.failed,true);
            assert.equal(owner.releaseRaw,null);
            assert.equal(owner.firstError.message,outcome);
        }
        await assert.rejects(bounded(owner.release()));
        assert.equal(releaseWrites,1);
        assert.equal(bindings,2);
        assert.equal(activeReads,2);
        assert.equal(receiptReads,mode === 'valid' ? 1 : 0);
        const status = await bounded(children[0].closed);
        const retained = fs.existsSync(path.join(state,'active.json'));
        assert.equal(retained,mode === 'disposition-failed');
        assert.equal(status.code === 0, mode === 'valid');
        const record = JSON.parse(fs.readFileSync(path.join(state,receipt)));
        assert.equal(record.reservation,owner.coordinationRecord.reservation);
        assert.equal(record.parentExitCode,0);
        return {releasedConfirmed:mode==='valid', retained, receiptPresent:true, releaseWrites,
                receiptReadsByOwner:receiptReads,repeatedReleaseRefused:true};
    } catch (error) {
        for (const {errors} of children) if (errors) console.error(errors);
        throw error;
    } finally {
        for (const {child} of children) if(child.exitCode===null && child.signalCode===null) child.stdin.end();
        await bounded(Promise.all(children.map(entry=>entry.closed)));
        const safe=fs.realpathSync(folder);
        assert.equal(path.dirname(safe),fs.realpathSync(scratch));
        assert(path.basename(safe).startsWith('DSG-protocol-'));
        fs.rmSync(safe,{recursive:true});
    }
}
async function main() {
    assert.equal(process.env.COMPUTERNAME.toUpperCase(),'DSG-SHARED');
    const [target,scratchArg]=process.argv.slice(2);
    const scratch=fs.realpathSync(scratchArg);
    assert.equal(path.parse(scratch).root.toUpperCase(),'O:\\');
    exact(python,runtimePin);
    const cases={};
    for (const mode of ['valid','response-lost','disposition-failed']) cases[mode]=await test(scratch,mode);
    const document={schema:'BKL046_R17_R18_R2_NODE_RELEASE_REPLICA_V1',cases,guardianPin,adapterPin,ownerPin,
        formalParentCompletionSimulated:true,canonicalRegistryAccesses:0,nativeAdmissionRequested:false,pixInsightStarted:false};
    fs.writeFileSync(target,JSON.stringify(document,null,2)+'\n',{flag:'wx'});
    console.log(JSON.stringify(document));
}
main().catch(error=>{console.error(error);process.exitCode=1;});
