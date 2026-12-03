"""Run a real WinForms witness with the installed coordinator on an isolated registry."""
import base64
from hashlib import sha256
import json
import os
from pathlib import Path
from queue import Queue
import subprocess as sp
import sys
from threading import Thread
from time import monotonic,sleep
from uuid import uuid4

kit, work, code, node, adapter, wire, sample, previous=map(Path,sys.argv[1:])
assert sha256(code.read_bytes()).hexdigest()=="d09aab4e9e1d20841503dbd6f4a520b7a2d4b738eeb06adecd339f7cf59b2335"
sys.path.insert(0,str(kit))
from owned_window import OriginalChild,session_of
from native_parent import ExactChild
from supervisor_ui import IgapsWindow
from terminal_console import BoundConsole,PREFIX
from verifica_evidenza import Variable15Evidence
sys.path.insert(0,str(previous))
from r4_replica_helpers import ENTRY,creation

def pin(raw):
    return sha256(raw).hexdigest()

def say(proc,data):
    proc.stdin.write((json.dumps(data)+"\n").encode())
    proc.stdin.flush()

def receive(proc):
    q=Queue()
    Thread(target=lambda:q.put(proc.stdout.readline()),daemon=True).start()
    line=q.get(timeout=15)
    assert line,proc.stderr.read().decode(errors="replace")[:2000]
    return json.loads(line)

def wait_window(child,title):
    stop=monotonic()+8
    while monotonic()<stop:
        try:
            return child.window(lambda value:value==title)
        except (ValueError,RuntimeError) as error:
            if str(error)!="ORIGINAL_WINDOW_NOT_UNIQUE":
                raise
            sleep(.06)
    raise RuntimeError("WITNESS_WINDOW_TIMEOUT")

def emit(path,value):
    raw=json.dumps(value,sort_keys=True,indent=2).encode()+b"\n"
    with path.open("xb") as f:
        f.write(raw)

assert session_of(os.getpid())>0
work.mkdir()
state=work/"state-replica"
products=work/"products"
products.mkdir()
guard=sp.Popen([sys.executable,"-I","-S","-B","-c",ENTRY,str(code),str(state)],
               stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE)
child=OriginalChild()
try:
    ready=receive(guard)
    assert ready["status"]=="LEASE_READY"
    marker_path=work/"marker.txt"
    title="BKL-046 Variable15 witness"
    body=(kit/"testimone.ps1").read_text()
    script=f"& {{\n{body}\n}} -Title '{title}' -MarkerPath '{marker_path}'"
    payload=base64.b64encode(script.encode("utf-16-le")).decode("ascii")
    exe=Path(r"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe")
    child.launch(exe,pin(exe.read_bytes()),["-NoProfile","-NonInteractive","-EncodedCommand",payload],no_console=True)
    identity=wait_window(child,title)
    original=ExactChild(child)
    proc=dict(pid=identity["pid"],creationFiletime=identity["creationFiletime"],
              sessionId=identity["sessionId"],windowId=hex(int(identity["hwnd"])))
    say(guard,dict(command="BIND_ORIGINAL",pid=proc["pid"],creationFiletime=proc["creationFiletime"]))
    ack=receive(guard)
    assert ack["status"]=="ORIGINAL_BOUND" and ack["pid"]==proc["pid"]
    assert ack["creationFiletime"]==proc["creationFiletime"] and ack["callerPid"]==os.getpid()
    scope=dict(requestId=str(uuid4()),reservation=ready["reservation"],subjectSha256="a"*64,
               admissionBindingSha256="b"*64)
    context=work/"context.json"
    emit(context,dict(scope,pid=proc["pid"],creationFiletime=proc["creationFiletime"],callerPid=os.getpid(),
         guardianPid=guard.pid,guardianCreationFiletime=creation(guard.pid),
         inputManifestSha256="1ed958186e6395c754cbc3cc2ded6433d1b73699f65c56e39f0441ef0c8187ec"))
    raw=sp.run([str(x) for x in (node,kit/"custodia.cjs",adapter,wire,sys.executable,
              previous/"verifica-stato.py",code,state,context,sample,products)],
              capture_output=True,timeout=55)
    assert raw.returncode==0,raw.stderr.decode(errors="replace")[:2000]
    custody=json.loads(raw.stdout)
    assert custody["observed"]>3
    box=products/scope["requestId"]
    context=dict(scope,process=proc,storageBindingSha256=pin((box/"binding.json").read_bytes()),
                 inventorySha256=custody["packedSha256"],diagnosticSha256=custody["diagnosticSha256"],
                 diagnosticSealSha256=pin((box/"diagnostics-seal.json").read_bytes()),
                 sealSha256=pin((box/"numerical-seal.json").read_bytes()),
                 storageDirectoryIdentity=list(Variable15Evidence.identity(box)))
    evidence=Variable15Evidence(box,context)
    evidence.check(context)
    marker=PREFIX+" ".join(context[key] for key in
        ("requestId","reservation","subjectSha256","admissionBindingSha256","inventorySha256"))
    marker_path.write_text(marker,encoding="ascii")
    sleep(.4)
    ui=IgapsWindow(original,context,evidence)
    console=BoundConsole(ui,context)
    observed=console.capture()
    with (work/"frame.bmp").open("xb") as f:
        f.write(observed["frame"])
    with (work/"console.txt").open("xb") as f:
        f.write(observed["console"])
    exit_result=console.close()
    assert exit_result["sameHandle"] and exit_result["code"]==0 and exit_result["normalClose"]
    assert marker in observed["console"].decode()
    say(guard,{"command":"RELEASE"})
    assert receive(guard)["status"]=="LEASE_RELEASED" and guard.wait(timeout=10)==0
    released=(state/(scope["reservation"]+"-released.json")).read_bytes()
    assert not (state/"active.json").exists() and json.loads(released)["parentExitCode"]==0
    emit(work/"riscontro.json",dict(window=proc,observation=observed["observation"],exit=exit_result,
         custody=custody,coordinatorReleaseSha256=pin(released),canonicalRegistryAccessed=False,
         nativeExecutions=0,witnessWasPowerShellWinForms=True))
finally:
    if guard.poll() is None:
        guard.stdin.close()
        guard.wait(timeout=8)
    if getattr(child,"_child",None) and child._child.poll() is None:
        child._child.wait(timeout=25)
