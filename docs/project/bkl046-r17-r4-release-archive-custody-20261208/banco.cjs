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
const guardianPin = '5b8a23af3050e95db9032488d8b18e9eb9a69bc662dd045d558105c0f8a6252f';
const adapterPin = '729f4c16716ca30f082db8a337ca8b7baa05e7ea269b8d3e3ac99b81842bcd74'.toLowerCase();
const handoffPin = '10cc03625aae25ef9cd02f05a64bbab128a1977308bf4cfdee37642b33503049';
const common = 'K:/DigitalStarGate/pixinsight-coordination-20261114-r1/coordinator.py';
const operation = '8cafd774c62849b2f9c3193f1f82c98b';
const hash = raw => crypto.createHash('sha256').update(raw).digest('hex');
const originalParent = path.join(__dirname, 'probe_parent_run.py');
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
    ' module.__file__=file',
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
    'archive=state.parent/operation/"archive"',
    'if mode=="response-lost":',
    ' def result(value, *, flush):',
    '  if json.loads(value).get("status")=="LEASE_RELEASED":',
    '   raise BrokenPipeError("FIXTURE_RELEASE_ACK_DROPPED")',
    '  builtins.print(value,flush=flush)',
    ' module.print=result',
    'if mode=="during-release":',
    ' original=module.Lease.release_after_exit',
    ' def test_custody(self,code):',
    '  folder=archive/("api-probe-"+operation)',
    '  for leaf in module.ARCHIVE_MEMBERS:',
    '   try:',
    '    with (folder/leaf).open("r+b"):raise AssertionError("PROTECTED_MEMBER_WRITABLE")',
    '   except PermissionError:pass',
    '   try:(folder/leaf).unlink()',
    '   except PermissionError:pass',
    '   else:raise AssertionError("PROTECTED_MEMBER_DELETABLE")',
    '  try:folder.rename(folder.with_name("replacement"))',
    '  except PermissionError:pass',
    '  else:raise AssertionError("PROTECTED_DIRECTORY_RENAMEABLE")',
    '  return original(self,code)',
    ' module.Lease.release_after_exit=test_custody',
    'raise SystemExit(module.serve("BKL-051",operation,state,share_launch_custody=True,archive_root=archive))',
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

const fixtureParent = pyLoad + '\nproviderPin="6b501cdc467ae111dd342929cb028362c465d57a9114c0a4889ec71fa7507de5"\n' + '\n' + [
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
    'custody=sys.modules["parent_handoff"].accept_and_confirm()',
    'fixture=load(str(pathlib.Path(root)/"provider/collauda.py"),providerPin)',
    'folder=pathlib.Path(folder)',
    'sys.modules["replica"]=types.ModuleType("replica")',
    'c=fixture.ROOT',
    'storage=fixture.load("probe_storage_custody",c/"base/probe_storage_custody.py")',
    'fixture.load("release_custody",c/"base/release_custody.py")',
    'fixture.load("pubblica",c/"pubblica.py")',
    'provider=fixture.load("probe_providers",c/"probe_providers.py")',
    'fixture.OPERATION=folder.name',
    'cmd=json.loads(sys.stdin.buffer.readline())',
    'proof={}',
    'def seal(subject):',
    ' files=provider.WindowsFiles()',
    ' def identity(handle):',
    '  device,file_id=files.identity(handle)',
    '  return [str(device),file_id.hex()]',
    ' folder=subject.permanent_root',
    ' from contextlib import ExitStack',
    ' with ExitStack() as custody:',
    '  custody.enter_context(storage.pin_directories(storage.WinDirectories(),subject.permanent_binding))',
    '  directory=identity(custody.enter_context(files.directory(folder)))',
    '  rows={}',
    '  for pin in subject.permanent_records:',
    '   leaf=pathlib.Path(pin["path"]).name',
    '   handle,stream=custody.enter_context(files.reader(folder/leaf))',
    '   raw=stream.read(pin["byteLength"]+1)',
    '   assert len(raw)==pin["byteLength"] and hashlib.sha256(raw).hexdigest()==pin["sha256"]',
    '   rows[leaf]=dict(identity=identity(handle),byteLength=len(raw),sha256=pin["sha256"])',
    '  proof.update(operation=fixture.OPERATION,reservation=cmd["reservation"],directory=directory,records=rows)',
    'report=fixture.run(folder,mode,provider,storage,seal)',
    'ok=report["releaseEligible"]',
    'result=dict(state="COMPLETED_FILES_RELEASED" if ok else "HOLD",normalParentZeroEligible=ok)',
    'print(json.dumps(dict(protocol="DSG_CAL_API_PARENT_RESPONSE_V1",scope=dict(operationRef=fixture.OPERATION),command="exit",parentExit0Eligible=ok,scientificAcceptance=False,result=result,providerResult=report,archiveProof=proof)),flush=True)',
    'raise SystemExit(0 if ok else 1)',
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
const ownerPin = '8726c8497fd7516e9aa524c5a9bb8ebc343e752061f912dfa35f98f9ace38e36';

async function test(scratch, mode) {
    const folder = fs.mkdtempSync(path.join(scratch, 'DSG-protocol-'));
    const state = path.join(folder, 'state');
    fs.mkdirSync(state);
    const lockPath = path.join(state, 'host.lock');
    fs.closeSync(fs.openSync(lockPath, 'wx'));
    const pin = JSON.parse(cp.execFileSync(python, ['-I', '-B', '-S', '-c', lockProbe,
        path.join(__dirname, 'release_custody.py'), paths['release_custody.py'], lockPath, 'pin'],
        {windowsHide:true, encoding:'utf8'}));
    const work=path.join(folder,operation);
    fs.mkdirSync(work);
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
                '8040513f4aff41ea013ad90afa80486377d50342a07af2f0978167681e18b11c', work,
                mode === 'altered-before-exit' ? 'accounting_changed' : 'normal'],
                {windowsHide:true,stdio:['pipe','pipe','pipe','pipe','pipe','pipe']})));
        const child = reservation.child;
        assert.equal(child,children[1].child);
        const transport = {
            child, streams:[child.stdin,child.stdout,child.stderr], pending:null, failed:false,
            closed:null, custody(){assert.equal(this.child,child);},
            lastResponse:null
        };
        owner.attachTransport(transport);
        const lines=readline.createInterface({input:child.stdout});
        const response=new Promise((resolve,reject)=>{
            lines.once('line',line=>resolve(JSON.parse(line)));
            lines.once('close',()=>reject(Error('Missing provider report')));
        });
        child.stdin.end(JSON.stringify({reservation:owner.coordinationRecord.reservation})+'\n');
        transport.lastResponse=await bounded(response);
        transport.closed=await bounded(children[1].closed);
        const before=mode==='altered-before-exit';
        const late=mode==='altered-after-exit' || mode==='same-bytes-new-file' || mode==='wrong-reservation';
        const retain=before || late;
        const lost=mode==='response-lost';
        assert.deepEqual(transport.closed,{code:before ? 1 : 0,signal:null});
        assert.equal(transport.lastResponse.providerResult.releaseEligible,!before);
        const receipt=owner.coordinationRecord.reservation+'-released.json';
        const accounting=path.join(work,'archive','api-probe-'+operation,'postexit-accounting.json');
        if(mode==='altered-after-exit'){
            const original=fs.readFileSync(accounting,'utf8');
            const altered=original.replace('"sharedReleasePerformed":false','"sharedReleasePerformed":true ');
            assert.notEqual(altered,original);
            assert.equal(altered.length,original.length);
            fs.writeFileSync(accounting,altered);
            assert.equal(fs.readFileSync(accounting,'utf8'),altered);
        }
        if(mode==='same-bytes-new-file'){
            fs.renameSync(accounting,accounting+'.old');
            fs.copyFileSync(accounting+'.old',accounting,fs.constants.COPYFILE_EXCL);
            fs.unlinkSync(accounting+'.old');
        }
        if(mode==='wrong-reservation'){
            transport.lastResponse.archiveProof.reservation='00000000-0000-0000-0000-000000000000';
        }
        let outcome;
        if(retain || lost){
            await assert.rejects(bounded(owner.release()),error=>{
                outcome=error.message.split(/\r?\n/,1)[0].split(':',1)[0];
                return before ? /ORIGINAL_COMPLETED_TRANSPORT/.test(outcome) : /GUARDIAN_EXIT/.test(outcome);
            });
        }else{
            outcome=(await bounded(owner.release())).status;
            assert.equal(outcome,'LEASE_RELEASED');
        }
        await assert.rejects(bounded(owner.release()));
        assert.equal(releaseWrites,before ? 0 : 1);
        assert.equal(bindings,before ? 1 : 2);
        assert.equal(activeReads,before ? 1 : 2);
        assert.equal(receiptReads,retain || lost ? 0 : 1);
        const retained=fs.existsSync(path.join(state,'active.json'));
        assert.equal(retained,retain);
        const receiptPath=path.join(state,receipt);
        assert.equal(fs.existsSync(receiptPath),!retain);
        let guardianRefusal=null;
        if(!retain){
            const record=JSON.parse(fs.readFileSync(receiptPath));
            assert.equal(record.reservation,owner.coordinationRecord.reservation);
            assert.equal(record.parentExitCode,0);
        }else{
            assert(fs.readFileSync(path.join(state,'active.json')).equals(owner.activeRaw));
            if(late){
                const values={'altered-after-exit':'ARCHIVE_RELEASE_BYTES',
                    'same-bytes-new-file':'ARCHIVE_RELEASE_FILE_IDENTITY_OR_SIZE',
                    'wrong-reservation':'ARCHIVE_RELEASE_SCOPE'};
                guardianRefusal=values[mode];
                assert(children[0].errors.includes(guardianRefusal),children[0].errors);
            }
        }
        return {outcome,retained,receiptPresent:!retain,releaseWrites,guardianRefusal,confirmed:!retain && !lost,
                providerResult:transport.lastResponse.providerResult,custodyMutationRefused:mode==='during-release'};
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
    for (const mode of ['valid','altered-before-exit','altered-after-exit','same-bytes-new-file','wrong-reservation','during-release','response-lost']) cases[mode]=await test(scratch,mode);
    const document={schema:'BKL046_R17_ARCHIVE_CUSTODY_R4_RELEASE_REPLICA_V1',cases,guardianPin,adapterPin,ownerPin,
        formalParentCompletionSimulated:true,canonicalRegistryAccesses:0,nativeAdmissionRequested:false,pixInsightStarted:false};
    fs.writeFileSync(target,JSON.stringify(document,null,2)+'\n',{flag:'wx'});
    console.log(JSON.stringify(document));
}
main().catch(error=>{console.error(error);process.exitCode=1;});
