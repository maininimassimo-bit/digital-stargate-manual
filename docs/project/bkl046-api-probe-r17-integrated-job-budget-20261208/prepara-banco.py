from hashlib import sha256
from pathlib import Path

root=Path(__file__).resolve().parent


def checked(leaf,pin):
    raw=(root/leaf).read_bytes()
    assert sha256(raw).hexdigest()==pin
    return raw.decode("utf-8-sig").replace("\r\n","\n")


def change(text,old,new):
    assert text.count(old)==1,old
    return text.replace(old,new)


handoff=checked("handoff-job.cjs","5865981d1c9b19b673780bebbf20ef569cf8c5169bcdcc242b98874c79588936")
handoff=change(handoff,"const consumed = new WeakSet();",
               "const crypto = require('node:crypto');\nconst consumed = new WeakSet();")
handoff=change(handoff,"=== 'handle,protocol'","=== 'budget,handle,protocol'")
handoff=change(handoff,"        const frame = Buffer.from(JSON.stringify({", """        need(job.budget && typeof job.budget === 'object' && !Array.isArray(job.budget), 'BUDGET_PACKET');
        const orderedBudget = Object.fromEntries(Object.keys(job.budget).sort().map(key => [key,job.budget[key]]));
        const budgetSha256 = crypto.createHash('sha256').update(JSON.stringify(orderedBudget)).digest('hex');
        const frame = Buffer.from(JSON.stringify({""")
handoff=change(handoff,"=== 'jobValidated,operation,reservation,status' &&",
               "=== 'budgetSha256,jobValidated,operation,reservation,status' &&\n                         result.budgetSha256 === budgetSha256 &&")
(root/"handoff-job-budget.cjs").write_bytes(handoff.encode())

parent=checked("parent-job.py","d41e4246249b312dbb0e8087deaf1ccaccd897575036e1e2043561febb47e775")
parent=change(parent,"import ctypes","import ctypes\nfrom hashlib import sha256\nfrom anchor_budget import from_packet, attach_to_parent")
parent=change(parent,"def accept_and_confirm():","def accept_and_confirm(*, reviewed_seconds, budget_type):")
parent=change(parent,'set(job) != {"protocol", "handle"}','set(job) != {"protocol", "handle", "budget"}')
parent=change(parent,"    custody.require_live()\n    response",'''    custody.require_live()
    budget_packet = job["budget"]
    anchor = from_packet(budget_packet, operation=expected["operation"], reservation=expected["reservation"],
                         guardian=tuple(expected["guardian"]), reviewed_seconds=reviewed_seconds)
    budget = attach_to_parent(anchor,budget_type)
    budget_sha = sha256(json.dumps(budget_packet,sort_keys=True,separators=(",",":")).encode("ascii")).hexdigest()
    response''')
parent=change(parent, '"jobValidated":True,','"jobValidated":True, "budgetSha256":budget_sha,')
parent=change(parent,"    return custody, handle\n","    return custody, handle, anchor, budget\n")
(root/"parent-job-budget.py").write_bytes(parent.encode())

script=checked("banco.cjs","79fe16a900b23636a3b320f4522197190cf54d669da812120ff3115c48b8f852")
script=script.split("const guardianJobPin =",1)[0]
script=change(script,",\n    'parent_handoff.py':'59172d4ee1ab7450864d53ce502c5d4e976a9fa0833731a0cab56413c378e79a'","")
start=script.index("const fixtureGuardian =")
end=script.index("const lockProbe =",start)
script=script[:start]+"""const fixtureGuardian=pyLoad+'\\n'+[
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
].join('\\n');

"""+script[end:]
start=script.index("const fixtureParent =")
end=script.index("async function bounded",start)
script=script[:start]+"""const fixtureParent=pyLoad+'\\n'+[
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
    'witness="from pathlib import Path; Path(\\'effect\\').touch(exist_ok=False)"',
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
].join('\\n');

"""+script[end:]
extension=(root/"estensione.cjs.txt").read_text(encoding="utf-8-sig")
pins={"__JOB_PIN__":"b597c0d49dd213c405a7f379609bb29932538a4af71c6a2c472b1962cf0ff62e",
      "__ANCHOR_PIN__":"ffec1402b6aad6ba733eb179cc5e76624677705902f001cae5da3b2e98323d11",
      "__HANDOFF_PIN__":sha256(handoff.encode()).hexdigest(),"__PARENT_PIN__":sha256(parent.encode()).hexdigest()}
for name,value in pins.items():
    extension=extension.replace(name,value)
(root/"banco-integrato.cjs").write_bytes((script+extension).encode())
