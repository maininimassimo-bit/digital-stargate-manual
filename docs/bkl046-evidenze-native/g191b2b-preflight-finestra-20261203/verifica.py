import base64
import ctypes as ct
from hashlib import sha256
import json
from pathlib import Path
import sys
from time import monotonic,sleep

argv=list(map(Path,sys.argv[1:]))
base,out,archive=argv[:3]
sys.path.insert(0,str(base))
from native_parent import NativeParent
from terminal_console import PREFIX
from owned_window import OriginalChild,WindowCallback,bind,check,ui,wt
from win32_command_primitives import style

PS=Path(r"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe")
SOURCE=(base/"testimone.ps1").read_text()
TITLE="BKL-046 G191B2B GUI witness"
BINDING=dict(requestId="10000000-1000-4000-9000-000000000001",
    reservation="20000000-2000-4000-9000-000000000001",subjectSha256="a"*64,
    admissionBindingSha256="b"*64,originalParent={"pid":73,"creationFiletime":"134400000010000001"})
MARK=PREFIX+" ".join([*(BINDING[k] for k in ("requestId","reservation","subjectSha256",
    "admissionBindingSha256")),"feb6a3517256de479188175d51228710489abbdcd1d7b0de9914a79c6445e383"])

def encode(value):
    return json.dumps(value,sort_keys=True,separators=(",",":")).encode()
def pin(raw):
    return sha256(raw).hexdigest()
def wait_for(checker):
    end=monotonic()+8
    while monotonic()<end:
        try:
            result=checker()
            if result is not None:return result
        except (RuntimeError, ValueError) as error:
            if str(error)!="ORIGINAL_WINDOW_NOT_UNIQUE":raise
        sleep(.04)
    raise ValueError("witness deadline")
def launch(journal, marker=MARK):
    code="& {\n"+SOURCE+"\n} -Title '"+TITLE+"' -Journal '"+str(journal)+"' -Marker '"+marker+"'"
    packet=base64.b64encode(code.encode("utf-16-le")).decode("ascii")
    child=OriginalChild()
    child.launch(PS,pin(PS.read_bytes()),["-NoProfile","-NonInteractive","-EncodedCommand",packet],no_console=True)
    return child
def control(window):
    scan=bind(ui,"EnumChildWindows",[wt.HWND,WindowCallback,wt.LPARAM],wt.BOOL)
    name=bind(ui,"GetClassNameW",[wt.HWND,wt.LPWSTR,ct.c_int],ct.c_int)
    ctl=bind(ui,"GetDlgCtrlID",[wt.HWND],ct.c_int)
    seen=[]
    @WindowCallback
    def add(hwnd,_):
        text=ct.create_unicode_buffer(256)
        if name(hwnd,text,len(text)) and text.value.startswith("WindowsForms10.EDIT.") and not style(hwnd,-16)&0x0800:
            seen.append(dict(hwnd=str(hwnd),className=text.value,controlId=ctl(hwnd)))
        return True
    scan(int(window["hwnd"]),add,0)
    assert len(seen)==1,seen
    return seen[0]
def close_fixture(child):
    if child and child.observe()["state"]=="RUNNING":
        window=child.window(lambda text:text==TITLE)
        post=bind(ui,"PostMessageW",[wt.HWND,wt.UINT,wt.WPARAM,wt.LPARAM],wt.BOOL)
        check(post(int(window["hwnd"]),0x10,0,0))
        done=wait_for(lambda:child.observe() if child.observe()["state"]=="EXITED" else None)
        assert done["exitCode"]==0


from zipfile import ZipFile
from uuid import uuid4
import runpy

freeze=runpy.run_path(str(base/"freeze_outputs.py"))["freeze"]
receipt=archive.read_bytes()
assert pin(receipt)=="a79c653dcfb3e346e71ec80097106cb5e32ad8cde473f472955f0c9b56ab7d42"
numerical=json.loads(receipt)["assays"][0]["result"]
assert numerical["schema"]=="BKL046_G191B2B_PJSR_APERTURE_RESULT_V1" and len(numerical["cases"])==4
metrics=encode(numerical)
fixture=numerical["fixtureSha256"]

import base64
import datetime
import os
import subprocess

coordinator,node,consumer,preflight_kit,renderer,subject=argv[3:]
assert pin(coordinator.read_bytes())=="d09aab4e9e1d20841503dbd6f4a520b7a2d4b738eeb06adecd339f7cf59b2335"
operation="BKL046_G191B2B_9661_DSG_SHARED_001"
def recv(child):
    line=child.stdout.readline(8193)
    assert line and len(line)<8193, line
    return json.loads(line)

def send(child,data):
    child.stdin.write(encode(data)+b"\n")
    child.stdin.flush()

def start_guard(state):
    code="import os,runpy,sys; from pathlib import Path; c=runpy.run_path(sys.argv[1]); sys.exit(c['serve']('BKL-046',sys.argv[2],state=Path(sys.argv[3])))"
    return subprocess.Popen([sys.executable,"-I","-S","-B","-c",code,str(coordinator),operation,str(state)],
                            stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)

def bind_witness(guardian,identity):
    send(guardian,dict(command="BIND_ORIGINAL",pid=identity["pid"],creationFiletime=identity["creationFiletime"]))
    result=recv(guardian)
    assert result["status"]=="ORIGINAL_BOUND" and result["pid"]==identity["pid"]
    assert str(result["creationFiletime"])==identity["creationFiletime"]

def utc_now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()

def postexit(guardian,context,observed,products,case,active,original,released):
    def binary(raw):
        return base64.b64encode(raw).decode("ascii")
    job=dict(case="valid",context=context,activePath=str(active),originalPath=str(original),releasedPath=str(released),
             archive=binary((case/"numerical.zip").read_bytes()),
             seal=binary((products/"numerical-seal.json").read_bytes()),
             console=binary(observed["console"]),frame=binary(observed["frame"]),
             observation=observed["observation"],exit=observed["exit"],
             sealedUtc=datetime.datetime.fromtimestamp((products/"numerical-seal.json").stat().st_mtime,
                 datetime.timezone.utc).isoformat(),observedUtc=utc_now())
    with subprocess.Popen([str(node),str(consumer)],stdin=subprocess.PIPE,stdout=subprocess.PIPE) as launcher:
        send(launcher,job)
        release=recv(launcher)
        assert release=={"command":"RELEASE"}
        send(guardian,release)
        ack=recv(guardian)
        assert ack=={"status":"LEASE_RELEASED"}
        send(launcher,ack)
        confirmation=recv(launcher)
        assert confirmation["status"]=="LEASE_RELEASED"
        assert confirmation["commonReceiptSha256"]==pin(released.read_bytes())
        launcher.stdin.close()
        assert launcher.wait(timeout=10)==0
    assert guardian.wait(timeout=10)==0 and not active.exists()
    return confirmation

ENTRY_PIN='35b75a78c0be7d8c05bc875f604cb439853ae3de0d6f9656433fe83a8645f9df'
def rewrite(text,left,right):
    assert text.count(left)==1
    return text.replace(left,right,1)

def authorize_window(case, guard, ready, state, trust_file, trust_pin, request_id, corrupt):
    if pin(trust_file.read_bytes()) != trust_pin:
        raise ValueError("Issuer trust bytes changed")
    entry_path = preflight_kit / "real-guardian-preflight.py"
    raw = entry_path.read_bytes()
    if pin(raw) != ENTRY_PIN:
        raise ValueError("Archived preflight helper differs")
    ns = {"__name__": "pinned_preflight_fixture"}
    exec(compile(raw, str(entry_path), "exec"), ns)
    javascript = ns["adapt_harness"](preflight_kit, ready, guard.pid, state)
    javascript = javascript.replace("51515151-5151-4151-9151-515151515151", request_id)
    javascript = rewrite(javascript,
        'const pub=role=>keys[role].publicKey.export({format:"der",type:"spki"}).toString("base64");',
        'const issuerTrust=JSON.parse(fs.readFileSync(process.argv[6]));\n'
        'const pub=role=>role==="supervisor"?issuerTrust.supervisorPublic:'
        'keys[role].publicKey.export({format:"der",type:"spki"}).toString("base64");')
    javascript = rewrite(javascript,
        'verifiedR4Ready:true,nativePermissionExercised:false',
        'verifiedR4Ready:true,nativePermissionExercised:false,binding,supervisorPublic:result.supervisorPublic')
    if corrupt:
        javascript = rewrite(javascript, 'const result=prepareLaunch(options);',
            'options.binding={...binding,admissionBindingSha256:"0".repeat(64)};'
            'const result=prepareLaunch(options);')
    script = case/"preflight.cjs"
    script.write_text(javascript, encoding="utf-8", newline="\n")
    staging = case/"preflight-files"
    staging.mkdir()
    result = subprocess.run([str(x) for x in (node,script,preflight_kit,renderer,subject,staging,trust_file)],
                            capture_output=True,timeout=20)
    if corrupt:
        assert result.returncode != 0 and b"ADMISSION_BINDING_PIN" in result.stderr
        return None
    if result.returncode:
        raise RuntimeError(result.stderr.decode(errors="replace")[-2000:])
    record = json.loads(result.stdout)
    assert record["verifiedR4Ready"] and record["binding"]["reservation"] == ready["reservation"]
    assert record["binding"]["requestId"] == request_id
    assert record["supervisorPublic"] == json.loads(trust_file.read_bytes())["supervisorPublic"]
    return record["binding"]

results={}
for mode in ("bound","missing-original","changed-preflight"):
    case=out/mode
    case.mkdir()

    guard=start_guard(case/"state")
    ready=recv(guard)
    assert ready["status"]=="LEASE_READY"
    request_id=str(uuid4())
    BINDING.update(requestId=request_id,reservation=ready["reservation"],subjectSha256=pin(subject.read_bytes()))
    state=case/"state"
    reservation=ready["reservation"]
    active=state/"active.json"
    original=state/(reservation+"-original.json")
    released=state/(reservation+"-released.json")
    active_bytes=active.read_bytes()
    active_record=json.loads(active_bytes)
    assert active_record["milestone"]=="BKL-046" and active_record["operation"]==operation
    original_bytes=None
    def read_lease():
        if guard.poll() is not None or active.read_bytes()!=active_bytes or released.exists():
            return None
        if original_bytes is not None and original.read_bytes()!=original_bytes:
            return None
        return BINDING

    trust=case/"trust.json"
    issuer=subprocess.Popen([str(node),str(base/"issuer-harness.cjs"),sys.executable,str(base/"observe.py"),
                             str(trust),BINDING["subjectSha256"]],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    try:
        crypto_ready=recv(issuer)
        assert crypto_ready["status"]=="ISSUER_READY"
        verified=authorize_window(case,guard,ready,state,trust,crypto_ready["trustSha256"],request_id,
                                  mode=="changed-preflight")
        if verified is None:
            issuer.stdin.close()
            issuer.wait(timeout=10)
            guard.stdin.close()
            assert guard.wait(timeout=10)!=0 and active.read_bytes()==active_bytes
            assert not original.exists() and not released.exists() and not (case/"command.txt").exists()
            results[mode]=dict(held=True,preflightRejected=True,witnessStarted=False)
            continue
        assert verified.pop("operation")==operation
        assert pin(trust.read_bytes())==crypto_ready["trustSha256"]
        BINDING.update(verified)
    except BaseException:
        issuer.stdin.close()
        issuer.wait(timeout=10)
        guard.stdin.close()
        guard.wait(timeout=10)
        raise
    scope={k:v for k,v in BINDING.items() if k!="originalParent"}
    dispatch=case/BINDING["requestId"]
    dispatch.mkdir()
    products=case/"outputs"
    products.mkdir()
    (products/"numerical").mkdir()
    journal=case/"command.txt"
    (case/"metrics.input").write_bytes(metrics)
    marker_prefix=PREFIX+" ".join(scope[k] for k in ("requestId","reservation","subjectSha256","admissionBindingSha256"))
    events=[]
    def allow(action,payload):
        events.append(action)
        return payload["requestId"]==scope["requestId"] and payload["reservation"]==scope["reservation"]
    parent=NativeParent(dispatch,BINDING,read_lease,allow,lambda:launch(journal,marker_prefix))
    try:
        parent.start()
        identity=wait_for(lambda:parent.select(TITLE))
        window=parent.window()
        expected=dict(scope,inputManifestSha256=fixture,pid=identity["pid"],creationFiletime=identity["creationFiletime"])
        (case/"binding.input").write_bytes(encode(expected))


        try:
            assert pin(trust.read_bytes())==crypto_ready["trustSha256"]
            policy=dict(trustFile=str(trust),trustSha256=crypto_ready["trustSha256"],ticketFile=str(dispatch/"ticket.json"),
                        claimDirectory=str(dispatch/"claims"),expected=dict(scope,root=str(products),kit=str(case)))
            wake=dict(policy,waitMs=8000 if mode=="bound" else 600,expectTimeout=mode!="bound")
            bridge_job=dict(node=str(node),script=str(base/"bridge-harness.cjs"),
                            policyBase64=base64.b64encode(encode(wake)).decode("ascii"))
            draft=case/"bridge-job.tmp"
            draft.write_bytes(encode(bridge_job))
            draft.rename(case/"bridge-job.json")
            log=case/"bridge.log"
            def message(tag):
                if not log.exists():
                    return None
                for line in log.read_bytes().splitlines():
                    try:
                        item=json.loads(line)
                    except (ValueError,TypeError):
                        continue
                    if item.get("status")==tag:
                        return item
            bridge=wait_for(lambda:message("BRIDGE_WAITING"))
            assert bridge["parentPid"]==identity["pid"] and not original.exists()
            if mode=="bound":
                bind_witness(guard,identity)
                original_bytes=original.read_bytes()
            binding=dict(scope,operation=operation,pid=identity["pid"],creationFiletime=identity["creationFiletime"],
                         operatorPid=os.getpid(),guardianPid=guard.pid,nativePeer={k:identity[k] for k in ("pid","creationFiletime")},
                         activeSha256=pin(active_bytes),originalSha256=pin(original_bytes) if original_bytes else "0"*64)
            send(issuer,dict(policy=policy,context=dict(config=dict(binding=binding),root=str(products),kit=str(case)),
                             active=str(active),original=str(original),released=str(released)))
            issuer.stdin.close()
            issued=recv(issuer)
            assert issuer.wait(timeout=10)==0
        finally:
            if not issuer.stdin.closed:
                issuer.stdin.close()
            issuer.stdout.close()
            issuer.wait(timeout=10)
        if mode!="bound":
            assert issued=={"status":"REFUSED","code":"CAL9560_TICKET_HELD_BYTES"}
            wait_for(lambda:message("BRIDGE_TIMEOUT_NO_TICKET"))
            assert not (dispatch/"ticket.ready").exists() and active.read_bytes()==active_bytes and not released.exists()
            assert not (products/"numerical-seal.json").exists()
            results[mode]=dict(held=True,captureOrCloseSent=False,realTicketConsumed=False)
            continue
        assert issued["status"]=="ISSUED"
        assert wait_for(lambda:message("BRIDGE_CONSUMED"))["witnessPid"]==identity["pid"]
        proof=parent.accept_startup(issued["ticketSha256"])
        assert proof["native"]==identity and parent.state=="STARTUP_ACCEPTED"
        seal_file=products/"numerical-seal.json"
        wait_for(lambda:seal_file.exists() and seal_file.stat().st_size>0 or None)
        wait_for(lambda:(case/"started-fixture").exists() or None)
        seal=seal_file.read_bytes()
        assert json.loads((products/"binding.json").read_bytes())==expected
        seal_row=json.loads(seal)
        assert seal_row["bindingSha256"]==pin((products/"binding.json").read_bytes())
        assert seal_row["manifestSha256"]==pin(metrics)
        context=dict(scope,process=identity,storageBindingSha256=seal_row["bindingSha256"],
                     inventorySha256=seal_row["manifestSha256"],sealSha256=pin(seal))
        observed=parent.terminal(context,seal_file.read_bytes)
        assert observed["exit"]["code"]==0 and observed["exit"]["sameHandle"] and parent.state=="NATIVE_EXITED"
        assert (marker_prefix+" "+pin(metrics)).encode() in observed["console"]
        assert observed["observation"]["pid"]==expected["pid"]
        frozen=freeze(products,case/"numerical.zip",expected)
        assert frozen["sealSha256"]==pin(seal)
        assert frozen["inventorySha256"]==pin(metrics)
        (case/"exit.json").write_bytes(encode(observed["exit"]))
        (case/"console.txt").write_bytes(observed["console"])
        (case/"frame.bmp").write_bytes(observed["frame"])

        context.update(operation=operation,inputManifestSha256=fixture,pixInsightSha256="e"*64,
                           startedUtc=active_record["startedUTC"],activeSha256=pin(active_bytes),
                           originalSha256=pin(original_bytes))
        released_record=postexit(guard,context,observed,products,case,active,original,released)
        (case/"r4-released.json").write_bytes(released.read_bytes())
        (case/"signed-packet.json").write_bytes(encode(released_record["packet"]))
        (case/"context.json").write_bytes(base64.b64decode(released_record["contextBase64"],validate=True))
        (case/"peer-public.txt").write_text(released_record["peerPublic"],encoding="ascii")

        results[mode]=dict(events=events,archiveAndConsoleShareInventory=True,sameWitnessHandle=True,realGuardianReleaseReadBack=True,
                           originalExit=0,cases=frozen["cases"])
    finally:

        close_fixture(parent.child)
        if issuer.poll() is None:
            if not issuer.stdin.closed: issuer.stdin.close()
            issuer.wait(timeout=10)
        if guard.poll() is None:
            guard.stdin.close()
            assert guard.wait(timeout=10)!=0
            assert active.read_bytes()==active_bytes and not released.exists()
        guard.stdout.close()
        guard.stderr.close()

print(json.dumps(dict(cases=results,realWitnessWindow=True,startedViaFixtureTimer=True,actualSignedTicket=True,
    archivedG191B2BMetricsReused=True,canonicalRegistryAccessed=False,realR4Replica=True,genuineProcessInventory=True,sameLeasePreflight=True,samePreflightAndTicketSigner=True,ephemeralSigner=True,pixInsightStarted=False),sort_keys=True))



