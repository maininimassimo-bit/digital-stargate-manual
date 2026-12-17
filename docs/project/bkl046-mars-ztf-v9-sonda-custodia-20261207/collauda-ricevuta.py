"""Exercise the orientation stream over an actual local named pipe."""
import ctypes as ct
from ctypes import wintypes as w
from hashlib import sha256
import json
from os import getpid
from pathlib import Path
import subprocess
import sys
import tempfile
from time import monotonic
from uuid import uuid4

HERE=Path(__file__).parent
sys.path.insert(0,str(HERE))
from ammissione import LiveAdmission
from assembla import assemble
from conferma import wire
from fonte_r4 import ProcessWitness,ReadAuthority,identity,kernel
from pipe_locale import LocalPipe
from ricevuta_orientamento import RESULT,SCHEMA,endpoint_for,serve_orientation
from verifica import FIELDS,MODES,OPERATION


def client():
    data=json.loads(sys.stdin.buffer.readline())
    with LocalPipe(data["endpoint"],client=True) as pipe:
        frames=[]
        for field in FIELDS:
            row=data["report"]["fields"][field]
            for mode in MODES:
                frames.append(dict(kind="samples",field=field,mode=mode,width=row["width"],height=row["height"],
                    input=row["input"],samples=row["modes"][mode]))
        frames.append(dict(kind="complete",scope=data["scope"],pid=data["pid"]+(data["mode"]=="foreignPid")))
        if data["mode"]=="unordered":
            frames[0],frames[1]=frames[1],frames[0]
        if data["mode"]=="ambiguous":
            for frame in frames[:-1]:
                for sample in frame["samples"]:
                    sample["world"][0]=sample["world"][1]
        try:
            for seq,frame in enumerate(frames,1):
                raw=wire(dict(schema=SCHEMA,seq=seq,**frame))
                pipe.send_bytes(raw)
                ack=pipe.read_until(monotonic()+3,lambda:None)
                assert len(ack)>=4 and int(ack[:4],16)==len(ack)-4
                answer=json.loads(ack[4:])
                assert answer["schema"]==SCHEMA and answer["seq"]==seq and answer["requestSha256"]==sha256(raw).hexdigest()
            print(json.dumps(dict(received=answer["receiptSha256"])),flush=True)
        except OSError:
            print(json.dumps(dict(received=None)),flush=True)
    sys.stdin.buffer.readline()


def test(root,fixture,mode,node):
    reservation=str(uuid4())
    state=root/("record-"+reservation)/"state"
    state.mkdir(parents=True)
    guard=subprocess.Popen([sys.executable,"-I","-S","-B",str(HERE/"guardiano-replica.py"),str(state),"ordinary"],
        stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    clocks=[w.FILETIME() for _ in range(4)]
    guard_session=w.DWORD()
    assert (kernel.GetProcessTimes(int(guard._handle),*(ct.byref(it) for it in clocks)) and
        kernel.ProcessIdToSessionId(guard.pid,ct.byref(guard_session)))
    guardian=ProcessWitness(guard.pid,clocks[0].dwHighDateTime<<32|clocks[0].dwLowDateTime,guard_session.value)
    ready=json.loads(guard.stdout.readline())
    assert ready["status"]=="LEASE_READY"
    reservation=ready["reservation"]
    work=root/reservation
    work.mkdir()
    program=subprocess.Popen([sys.executable,"-I","-S","-B",str(Path(__file__)),"client"],
        stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    clocks=[w.FILETIME() for _ in range(4)]
    session=w.DWORD()
    assert kernel.GetProcessTimes(int(program._handle),*(ct.byref(it) for it in clocks))
    assert kernel.ProcessIdToSessionId(program.pid,ct.byref(session))
    original=ProcessWitness(program.pid,clocks[0].dwHighDateTime<<32|clocks[0].dwLowDateTime,session.value)
    guard.stdin.write(wire(dict(command="BIND_ORIGINAL",pid=original.pid,creationFiletime=str(original.creation)))+bytes([10]))
    guard.stdin.flush()
    assert json.loads(guard.stdout.readline())["status"]=="ORIGINAL_BOUND"
    names=("active.json",f"{reservation}-acquired.json",f"{reservation}-original.json")
    pins={name:sha256((state/name).read_bytes()).hexdigest() for name in names}
    authority=ReadAuthority(state,directory_id=identity(state,directory=True),reservation=reservation,
        original=original,guardian=guardian,caller_pid=getpid(),record_pins=pins,operation=OPERATION)
    admitted=authority.read()
    scope=dict(operation=OPERATION,session=original.session,reservation=reservation,request="testimone",
               subjectSha256="a"*64)
    nonce=uuid4().hex
    live=LiveAdmission(scope=scope,admission=admitted,nonce=nonce,endpoints=[endpoint_for(nonce)],
        seconds=15,operation=OPERATION)
    profile=dict(reservation=reservation,slot=221,configDirectory="C:/fixture")
    script,pin=assemble(scope=scope,nonce=nonce,live_pin=live.launch_pin(),native_profile=profile)
    assert script.startswith(b"#engine ECMA6\n") and b"executeReviewedOrientation(" in script
    assert b"MultiscaleGradientCorrection" not in script and b"SpectrophotometricFluxCalibration" not in script
    syntax=work/"syntax-fixture.js"
    syntax.write_bytes(script.partition(b"\n")[2])
    check=subprocess.run([node,"--check",str(syntax)],capture_output=True,timeout=4)
    assert check.returncode==0 and not check.stderr,check.stderr.decode()
    syntax.unlink()
    calls=0
    def check_live():
        nonlocal calls
        calls+=1
        live=authority.read()
        return dict(live,activeSha256="0"*64) if mode=="admissionDrift" and calls>=3 else live

    result=reason=None
    try:
        with LocalPipe(endpoint_for(nonce)) as pipe:
            pipe.begin_accept()
            data=dict(endpoint=endpoint_for(nonce),pid=program.pid,report=fixture,mode=mode,scope=scope)
            program.stdin.write(wire(data)+b"\n")
            program.stdin.flush()
            pipe.accept(4)
            try:
                result=serve_orientation(pipe,root=work,scope=scope,admitted=admitted,original=original,
                    read_live=check_live,verify_image=lambda proc:proc.pid==program.pid,
                    script_sha256=pin,max_arcsec=.05,seconds=12)
            except ValueError as exc:
                reason=str(exc)
        reply=json.loads(program.stdout.readline())
        if mode=="ordinary":
            assert reason is None and result and reply["received"]==result["observationSha256"]
            raw=(work/RESULT).read_bytes()
            assert sha256(raw).hexdigest()==reply["received"] and json.loads(raw)["scriptSha256"]==pin
        else:
            assert reason=={"foreignPid":"ZTF_ORIENTATION_CHANNEL_SCOPE","unordered":"ZTF_ORIENTATION_CHANNEL_ORDER",
                "admissionDrift":"ZTF_ORIENTATION_CHANNEL_PEER","ambiguous":"ZTF_ORIENTATION_OBSERVATION_NONUNIQUE"}[mode],reason
            assert not (work/RESULT).exists() and reply["received"] is None
        return dict(case=mode,reason=reason,receiptVerified=result is not None,compiledSha256=pin)
    finally:
        guardian.close()
        guard.stdin.close()
        assert guard.wait(timeout=5) in (0,1) and not guard.stderr.read()
        assert (state/"active.json").is_file() and not list(state.glob("*-released.json"))
        original.close()
        program.stdin.close()
        assert program.wait(timeout=5)==0 and not program.stderr.read()


if len(sys.argv)==2 and sys.argv[1]=="client":
    client()
else:
    with tempfile.TemporaryDirectory(prefix="orientation-receipt-",dir=HERE) as name:
        work=Path(name)
        fixture=work/"fixture.json"
        probe=subprocess.run([sys.executable,"-I","-S","-B",str(HERE/"collauda.py"),sys.argv[1],str(fixture)],
            capture_output=True,check=True,timeout=15)
        assert not probe.stderr
        cases=[test(work,json.loads(fixture.read_bytes()),mode,sys.argv[1])
            for mode in ("ordinary","foreignPid","unordered","admissionDrift","ambiguous")]
    print(json.dumps(dict(cases=cases,actualLocalNamedPipe=True,independentAstropyFITSFixture=True,
        trueNativeProbe=False,actualR4GuardianReplica=True,canonicalRegistryWritten=False,pixInsightStarted=False,nativeAdmission=False)))
