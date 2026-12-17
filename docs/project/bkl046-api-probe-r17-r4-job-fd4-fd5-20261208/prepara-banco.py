from hashlib import sha256
from pathlib import Path

root = Path(__file__).resolve().parent


def checked(leaf, pin):
    raw = (root / leaf).read_bytes()
    assert sha256(raw).hexdigest() == pin
    return raw.decode("utf-8-sig").replace("\r\n","\n")


def replace(text, old, new):
    assert text.count(old) == 1, old
    return text.replace(old, new)


handoff = checked("handoff.cjs", "10cc03625aae25ef9cd02f05a64bbab128a1977308bf4cfdee37642b33503049")
handoff = replace(handoff, "    const packet = bound.launchCustody;", """    need(bound.launchCustody && typeof bound.launchCustody === 'object', 'JOB_HANDOFF_REQUIRED');
    const {jobCustody:job, ...packet} = bound.launchCustody;
    need(job && Object.keys(job).sort().join(',') === 'handle,protocol' &&
         job.protocol === 'DSG_PI_TEMPORARY_JOB_HANDLE_V1' &&
         typeof job.handle === 'string' && decimal.test(job.handle) &&
         BigInt(job.handle) < ((1n << 64n) - 1n), 'TEMPORARY_JOB_SCOPE');""")
handoff = replace(handoff, "protocol:'DSG_PI_LAUNCH_HANDOFF_V1',","protocol:'DSG_PI_LAUNCH_JOB_HANDOFF_V1',")
handoff = replace(handoff, "        packet\n", "        packet, job\n")
handoff = replace(handoff, "=== 'operation,reservation,status' &&", "=== 'jobValidated,operation,reservation,status' &&\n                     result.jobValidated === true &&")
handoff = replace(handoff, "    need(typeof operation", "    consumed.add(child);\n    try {\n    need(typeof operation")
handoff = replace(handoff, "    consumed.add(child);\n\n    await", "\n    await")
handoff = replace(handoff, """        pipe.end(frame);
    });
}""", """        pipe.end(frame);
    });
    } catch (error) {
        if (!pipe.writableEnded) {
            pipe.once('error', () => {});
            pipe.end();
        }
        throw error;
    }
}""")
start = handoff.index("    try {\n    need(typeof operation") + len("    try {\n")
end = handoff.index("    } catch (error) {\n        if (!pipe.writableEnded)", start)
handoff = handoff[:start] + "".join(("    " + line if line.strip() else line) for line in
                                     handoff[start:end].splitlines(keepends=True)) + handoff[end:]
(root / "handoff-job.cjs").write_bytes(handoff.encode())

parent = checked("parent_handoff.py", "59172d4ee1ab7450864d53ce502c5d4e976a9fa0833731a0cab56413c378e79a")
parent = replace(parent, """from launch_custody import OriginalLaunchCustody""", """from launch_custody import OriginalLaunchCustody, parse_handle
from job_api import ExtendedLimits, checked, query_job
import ctypes""")
parent = replace(parent, '{"protocol", "expected", "packet"}','{"protocol", "expected", "packet", "job"}')
parent = replace(parent, 'DSG_PI_LAUNCH_HANDOFF_V1','DSG_PI_LAUNCH_JOB_HANDOFF_V1')
parent = replace(parent, '    response = (json.dumps({"status":"LAUNCH_CUSTODY_ACCEPTED",','''    job = value["job"]
    if type(job) is not dict or set(job) != {"protocol", "handle"} or job["protocol"] != "DSG_PI_TEMPORARY_JOB_HANDLE_V1":
        raise ValueError("R4_LAUNCH_HANDOFF_JOB_SCHEMA")
    handle = parse_handle(job["handle"])
    if handle in {custody.lock[0], custody.guardian[0]}:
        raise ValueError("R4_LAUNCH_HANDOFF_JOB_HANDLE_ALIAS")
    custody.api.require_private(handle)
    limits = ExtendedLimits()
    checked(query_job(handle, 9, ctypes.byref(limits), ctypes.sizeof(limits), None))
    if limits.basic.flags != 0x2000:
        raise ValueError("R4_LAUNCH_HANDOFF_JOB_LIMITS")
    custody.require_live()
    response = (json.dumps({"status":"LAUNCH_CUSTODY_ACCEPTED", "jobValidated":True,''')
parent = replace(parent, "    return custody\n", "    return custody, handle\n")
(root / "parent-job.py").write_bytes(parent.encode())

original = checked("banco-originale.cjs", "9674456e7777379c8a84c5eed3ccb6e8936a3664d620f5151c41690170000c7b")
prefix = original.split("async function test(mode) {")[0]
prefix = prefix.replace("5823caca7445efaff4475b40991f313296e6448dbA28ac29b3d444e15404bea7",
                        "baf39b4ed836641f29482d3a213be03e24da577a1098fc7a56d1789871d7411e")
begin = prefix.index("const fixtureGuardian =")
end = prefix.index("const lockProbe =", begin)
prefix = prefix[:begin] + """const fixtureGuardian = pyLoad + '\\n' + [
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
].join('\\n');

""" + prefix[end:]
begin = prefix.index("const fixtureParent =")
end = prefix.index("async function bounded", begin)
prefix = prefix[:begin] + """const fixtureParent = pyLoad + '\\n' + [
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
    'witness="from pathlib import Path; Path(\\'effect\\').touch(exist_ok=False)"',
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
].join('\\n');

""" + prefix[end:]
extension=(root / "estensione.cjs.txt").read_text(encoding="utf-8-sig")
pins = {"__HANDOFF_PIN__":sha256(handoff.encode()).hexdigest(),
        "__PARENT_PIN__":sha256(parent.encode()).hexdigest()}
for key,value in pins.items():
    extension = extension.replace(key,value)
(root / "banco.cjs").write_bytes((prefix+extension).encode())
