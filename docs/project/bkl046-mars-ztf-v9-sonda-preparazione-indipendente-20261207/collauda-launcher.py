"""Run the exact launcher up to its non-destructive native dispatch boundary."""
from base64 import b64decode
from contextlib import contextmanager
import ctypes as ct
from ctypes import wintypes as wint
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
from uuid import uuid4
from secrets import token_hex

HERE=Path(__file__).parent
sys.path.insert(0,str(HERE))
import avvia_sonda as launcher
from avvia_sonda import SCRIPT_LEAF,run_admitted_probe
from applicazione import observe_spawn
from ammissione import LiveAdmission
from preparazione_sonda import observe_preparation
from ricevuta_orientamento import endpoint_for
from rilascio import read_reply
from conferma import wire
from fonte_r4 import ProcessWitness,ReadAuthority,identity,kernel
from permessi_sonda import ProbeAuthority
from verifica import OPERATION,STATIC_SHA256

NODE=sys.argv[1]
def facts(witness):
    return dict(pid=witness.pid,creation=witness.creation,session=witness.session)
COUNTS=(0,0)


@contextmanager
def process(args):
    p=subprocess.Popen([NODE,*map(str,args)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    try:
        yield p
    finally:
        p.stdin.close()
        assert p.wait(timeout=5)==0 and not p.stderr.read()


def scenario(root,mode):
    root.mkdir()
    reservation=str(uuid4())
    work=root/reservation
    state=root/"state"
    claims=root/"claims"
    profile=root/"profile"
    for directory in (work,state,claims,profile):
        directory.mkdir()
    core=kernel.GetCurrentProcess
    core.restype=wint.HANDLE
    session=wint.DWORD()
    clocks=[wint.FILETIME() for _ in range(4)]
    assert kernel.GetProcessTimes(core(),*(ct.byref(it) for it in clocks)) and kernel.ProcessIdToSessionId(os.getpid(),ct.byref(session))
    parent=ProcessWitness(os.getpid(),clocks[0].dwHighDateTime<<32|clocks[0].dwLowDateTime,session.value)
    installed=dict(launcherSha256="a"*64,pixInsightSha256=launcher.EXECUTABLE_SHA256,
        r4ManifestSha256="c"*64,frozenInputsSha256=STATIC_SHA256)
    pins=root/"fixture-installed.json"
    pins.write_bytes(wire(installed))
    try:
        with process(["-e","process.stdin.resume()"]) as peer, process([HERE/"firma-fixture.cjs",pins]) as signer:
            guardian=observe_spawn(peer)
            try:
                active=wire(dict(protocol="DSG_PI_SERIAL_V1",milestone="BKL-046",operation=OPERATION,
                    reservation=reservation,coordinatorPid=peer.pid))
                orig=wire(dict(pid=parent.pid,creationFiletime=parent.creation,callerPid=os.getppid()))
                files=dict(zip(("active.json",f"{reservation}-acquired.json",f"{reservation}-original.json"),
                    (active,active,orig),strict=True))
                for name,raw in files.items():
                    (state/name).write_bytes(raw)
                authority=ReadAuthority(state,directory_id=identity(state,directory=True),reservation=reservation,
                    original=parent,guardian=guardian,caller_pid=os.getppid(),
                    record_pins={k:sha256(v).hexdigest() for k,v in files.items()},operation=OPERATION)
                admitted=authority.read()
                material=json.loads(signer.stdout.readline())
                lookup=subprocess.run([NODE,"-e","console.log(require(process.argv[1]).directoryIdentity(process.argv[2]))",
                    str(HERE/"consumo-sonda.cjs"),str(claims)],capture_output=True,check=True)
                config=dict(material["config"],claimDirectory=str(claims),claimIdentity=lookup.stdout.decode().strip())
                def forbidden(*args,**kwargs):
                    raise AssertionError("Unexpected action")
                with process([HERE/"ponte-sonda.cjs"]) as bridge:
                    controller=ProbeAuthority(bridge,config,read_live=authority.read,read_prepared=forbidden,
                        read_close=forbidden,read_exit=forbidden,fetch_packet=forbidden)
                    claim=controller.acquire()
                    assert controller.bind() and controller.shutdown()
                scope=dict(operation=OPERATION,reservation=reservation,session=parent.session,request="testimone",
                    subjectSha256=config["subjectSha256"])
                nonce=uuid4().hex
                token=token_hex(32)
                live=LiveAdmission(scope=scope,admission=admitted,nonce=nonce,endpoints=[endpoint_for(nonce)],
                    seconds=12,operation=OPERATION,token=token)
                live_pin=live.launch_pin()
                if mode=="observerDrift":
                    live_pin["tokenSha256"]="0"*64
                observer=subprocess.Popen([sys.executable,"-I","-S","-B",str(Path(__file__)),"observer"],
                    stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
                handoff=dict(state=state.as_posix(),work=work.as_posix(),profile=profile.as_posix(),
                    admitted=admitted,claim=claim,scope=scope,nonce=nonce,livePin=live_pin,
                    original=facts(parent),guardian=facts(guardian),caller=os.getppid(),
                    stateIdentity=list(identity(state,directory=True)),pins={k:sha256(v).hexdigest() for k,v in files.items()},
                    configuration={k:config[k] for k in ("installed","subjectSha256")})
                observer.stdin.write(wire(handoff)+bytes([10]))
                observer.stdin.flush()
                assert read_reply(observer.stdout,5)=={"ready":True}
                started=[]
                prepared=[]
                capacity_calls=[]
                def capacity():
                    capacity_calls.append(True)
                    return mode!="capacityDrop" or len(capacity_calls)<3
                def packet(request):
                    assert request["action"]=="START_ORIENTATION_PROBE" and request["operation"]==OPERATION
                    assert request["scriptSha256"]==sha256((work/SCRIPT_LEAF).read_bytes()).hexdigest()
                    prepared.append(dict(request))
                    observer.stdin.write(b"READ"+bytes([10]))
                    observer.stdin.flush()
                    independent=read_reply(observer.stdout,5)
                    if "reason" in independent:
                        raise ValueError(independent["reason"])
                    assert independent==request
                    candidate=dict(request,argvSha256="0"*64) if mode=="wrongCommand" else request
                    row=dict(request=candidate,claim=claim["claimSha256"],expired=False,foreignRole=False)
                    signer.stdin.write(wire(row)+bytes([10]))
                    signer.stdin.flush()
                    return b64decode(signer.stdout.readline().strip(),validate=True)
                def spawn(*args,**kwargs):
                    started.append(True)
                    raise AssertionError("Native process would start")
                previous=launcher.subprocess
                with process([HERE/"ponte-sonda.cjs"]) as bridge:
                    launcher.subprocess=SimpleNamespace(Popen=spawn)
                    try:
                        run_admitted_probe(work=work,authority=authority,claim=claim,scope=scope,nonce=nonce,live_token=token,
                            profile_directory=profile,profile_slot=221,title="testimone",window_class="testimone",
                            max_arcsec=.05,configuration=config,bridge=bridge,fetch_packet=packet,
                            verify_capacity=capacity,seconds=12)
                    except ValueError as exc:
                        reason=str(exc)
                    else:
                        raise AssertionError("Unexpected launcher success")
                    finally:
                        launcher.subprocess=previous
                        observer.stdin.close()
                        assert observer.wait(timeout=5)==0 and not observer.stderr.read()
                assert not started and len(prepared)==1 and (work/SCRIPT_LEAF).is_file()
                assert authority.read()==admitted and not list(state.glob("*-released.json"))
                assert reason=={"wrongCommand":"ZTF_PROBE_AUTH_PERMIT_SCOPE","capacityDrop":"ZTF_ORIENTATION_LAUNCH_CAPACITY","observerDrift":"ZTF_ORIENTATION_LAUNCH_PIN"}[mode],reason
                return dict(case=mode,reason=reason,preparedScriptSha256=prepared[0]["scriptSha256"],
                    installedBinaryHashVerified=True,twoExactFitsHeld=True,
                    distinctObserver=True,preparedRequestsMatched=mode!="observerDrift",pixInsightStarted=False)
            finally:
                guardian.close()
    finally:
        parent.close()


def observer_process():
    row=json.loads(sys.stdin.buffer.readline())
    original=ProcessWitness(**row["original"])
    guardian=ProcessWitness(**row["guardian"])
    try:
        authority=ReadAuthority(Path(row["state"]),directory_id=tuple(row["stateIdentity"]),
            reservation=row["admitted"]["reservation"],original=original,guardian=guardian,
            caller_pid=row["caller"],record_pins=row["pins"],operation=OPERATION)
        with observe_preparation(work=row["work"],read_live=authority.read,admitted=row["admitted"],
                claim=row["claim"],scope=row["scope"],nonce=row["nonce"],profile_directory=row["profile"],
                profile_slot=221,configuration=row["configuration"],seconds=12,live_pin=row["livePin"]) as read:
            print('{"ready":true}',flush=True)
            assert sys.stdin.buffer.readline()==b"READ"+bytes([10])
            try:
                reply=read()
                assert read()==reply
            except ValueError as exc:
                reply=dict(reason=str(exc))
            print(wire(reply).decode("ascii"),flush=True)
            assert not sys.stdin.buffer.read(1)
    finally:
        guardian.close()
        original.close()


if sys.argv[1:]==["observer"]:
    observer_process()
    sys.exit()

with tempfile.TemporaryDirectory(prefix="orientation-launcher-",dir=HERE) as name:
    cases=[scenario(Path(name)/mode,mode) for mode in ("wrongCommand","capacityDrop","observerDrift")]
print(json.dumps(dict(cases=cases,preArmedActualPipes=True,fixtureEd25519=True,independentPreparationObserved=True,
    processStarted=False,pixInsightStarted=False,nativeAdmission=False,canonicalRegistryWritten=False)))
