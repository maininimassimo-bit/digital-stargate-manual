"""Exercise the two local pipe directions under a uniquely named restricted SCM service."""
from concurrent.futures import ThreadPoolExecutor
import ctypes as ct
from ctypes import wintypes as w
from types import SimpleNamespace
from contextlib import contextmanager, ExitStack
from hashlib import sha1,sha256
import json
import os
from pathlib import Path
import re
import runpy
import struct
import subprocess
import sys
from time import monotonic,sleep
from uuid import uuid4

sys.path.insert(0,str(Path(__file__).parent))
from canale_osservatore_sonda import _check,serve_observer
from conferma import PIPE_PREFIX,require,wire
from fonte_r4 import ProcessWitness,kernel
from ingresso_padre import local_facts
from identita_emittente import hold_service_peer,_start_service_once
from permessi_processo_sonda import permit_process_observation,_dacl,_bytes
from custodia_processi import grant_issuer_observation
from pipe_locale import LocalPipe
from sicurezza_canale_sonda import LOGON_SID,endpoint_attributes
from vault_dpapi import primitives

RUNTIME=Path("C:/Program Files/DSG-MARS-v12-Signer")
WINDOWS=Path("C:/Windows/System32")
SCM_PIN="853655965770c2c0ff58975bb31226d3b1488f8a89c1649ae793ff4a5b823332"


def tag(name):
    require(re.fullmatch(r"DsgZtfSondaLab[0-9a-f]{12}",name),"ZTF_SCM_NAME")
    return name[-12:]


def service_sid(name):
    tag(name)
    return "S-1-5-80-"+"-".join(map(str,struct.unpack("<5I",sha1(name.upper().encode("utf-16le")).digest())))


def root_for(name):
    return Path("C:/Program Files")/("DSG-ZTF-SondaLab-"+tag(name))


def verify_scope(name):
    require(os.environ.get("COMPUTERNAME","").upper()=="DSG-SHARED" and
            Path(__file__).parent==root_for(name) and Path(sys.executable)==RUNTIME/"python/python.exe",
            "ZTF_SCM_SCOPE")


def exclusive(path,record):
    temporary=path.with_suffix(".pending")
    with temporary.open("xb") as file:
        file.write(wire(record))
        file.flush()
        os.fsync(file.fileno())
    temporary.rename(path)


def read(path):
    with path.open("rb") as file:
        raw=file.read(4097)
    body=json.loads(raw)
    require(0<len(raw)<=4096 and wire(body)==raw,"ZTF_SCM_FILE")
    return body


def await_record(path,seconds):
    deadline=monotonic()+seconds
    while monotonic()<deadline:
        try:
            return read(path)
        except FileNotFoundError:
            sleep(.05)
    raise TimeoutError("ZTF_SCM_READY")


@contextmanager
def endpoint(address,*,logon,sid,service_is_server):
    with endpoint_attributes(logon_sid=logon,service_sid=sid,service_is_server=service_is_server) as attrs:
        with LocalPipe(address,attrs) as listener:
            listener.begin_accept()
            yield listener


def self_handle():
    return kernel.GetCurrentProcess()


def request(pipe,witness,raw):
    def guard():
        _check(pipe,witness,server=True,check=lambda:True)
    guard()
    pipe.send_bytes(raw)
    return pipe.read_until(monotonic()+7,guard)


def accept_request(listener,witness,action):
    def guard():
        _check(listener,witness,server=False,check=lambda:True)
    deadline=monotonic()+10
    listener.accept_until(deadline,witness.check)
    raw=listener.read_until(deadline,guard)
    reply=action(raw)
    guard()
    listener.send_bytes(reply)
    require(listener.read_until(deadline,guard)==b"ACK","ZTF_SCM_ACK")


@contextmanager
def process_peers(sid):
    children, witnesses = [], []
    def dacl(child):
        with _dacl(int(child._handle)) as actual:
            return _bytes(actual)

    try:
        for _ in range(3):
            child = subprocess.Popen([sys.executable,"-I","-S","-B","-c","import sys; sys.stdin.buffer.read()"],
                                     stdin=subprocess.PIPE, creationflags=subprocess.CREATE_NO_WINDOW)
            children.append(child)
            times=[w.FILETIME() for _ in range(4)]
            session=w.DWORD()
            require(kernel.GetProcessTimes(int(child._handle),*(ct.byref(it) for it in times)) and
                    kernel.ProcessIdToSessionId(child.pid,ct.byref(session)),"ZTF_LAB_PROCESS_ID")
            creation=times[0].dwHighDateTime<<32|times[0].dwLowDateTime
            witnesses.append(ProcessWitness(child.pid,creation,session.value))
        prior=[dacl(child) for child in children]
        parent,guardian,observer=witnesses
        admission={"session":parent.session,"originalParentPid":parent.pid}
        authority=SimpleNamespace(original=parent,guardian=guardian,read=lambda:admission)
        with grant_issuer_observation(parent=children[0],guardian=children[1],observer=children[2],
                                      authority=authority,observer_witness=observer,service_sid=sid):
            require(all(dacl(child)!=original for child,original in zip(children,prior)),"ZTF_LAB_DACL_GRANT")
            yield [dict(pid=it.pid,creation=it.creation,session=it.session) for it in witnesses]
        require(all(dacl(child)==original for child,original in zip(children,prior)),"ZTF_LAB_DACL_RESTORE")
    finally:
        for witness in witnesses:
            witness.close()
        for child in children:
            child.stdin.close()
            try:
                child.wait(timeout=5)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait(timeout=5)


def verify_process_peers(peers):
    require(type(peers) is list and len(peers)==3 and len({it["pid"] for it in peers})==3,"ZTF_LAB_PROCESS_SET")
    for item in peers:
        witness=ProcessWitness(**item)
        try:
            require(witness.session>0,"ZTF_LAB_PEER_SESSION")
            unused=kernel.OpenProcess(1,False,witness.pid)
            if unused:
                kernel.CloseHandle(unused)
                raise ValueError("ZTF_LAB_UNEXPECTED_TERMINATE_RIGHT")
            require(ct.get_last_error()==5,"ZTF_LAB_TERMINATE_PROBE")
        finally:
            witness.close()

def controller(name):
    verify_scope(name)
    root=root_for(name)
    sid=service_sid(name)
    logon=subprocess.check_output([str(WINDOWS/"whoami.exe"),"/logonid"],text=True,timeout=4).strip()
    require(LOGON_SID.fullmatch(logon),"ZTF_SCM_LOGON")
    facts=local_facts()
    require(facts["session"]>0,"ZTF_SCM_INTERACTIVE_SESSION")
    first,second=(PIPE_PREFIX+uuid4().hex for _ in range(2))
    test=wire(dict(schema="BKL046_SCM_PIPE_LOOP_V1",nonce=uuid4().hex))
    expected=sha256(test).hexdigest()

    def observe(raw):
        require(raw==test,"ZTF_SCM_CHALLENGE")
        return wire(dict(observationSha256=expected))

    with (root/"pending"/"request.json").open("xb") as stream:
        stream.write(test)
        stream.flush()
        os.fsync(stream.fileno())
    cancel_address=PIPE_PREFIX+uuid4().hex
    with permit_process_observation(self_handle(),sid), endpoint(second,logon=logon,sid=sid,service_is_server=False) as listener, process_peers(sid) as process_observations:
        exclusive(root/"config.json",dict(caller=facts,logon=logon,issuer=first,observer=second,cancel=cancel_address,pendingSha256=expected,processPeers=process_observations))
        image='"'+str(Path(sys.executable))+'" -I -S -B "'+str(Path(__file__))+'" service '+name
        image_pin=sha256(image.encode("utf-8")).hexdigest()
        try:
            _start_service_once(name,"0"*64)
            raise AssertionError("Wrong service command accepted for START")
        except ValueError as exc:
            require(str(exc)=="ZTF_ISSUER_SCM_CONFIG","ZTF_SCM_WRONG_IMAGE_AT_START")
        require(_start_service_once(name,image_pin),"ZTF_SCM_START")
        try:
            _start_service_once(name,image_pin)
            raise AssertionError("Repeated START accepted")
        except ValueError as exc:
            require(str(exc)=="ZTF_ISSUER_SCM_ALREADY_ACTIVE","ZTF_SCM_REPEATED_START")
        status=await_record(root/"result"/"ready.json",12)
        require(status["restricted"] is True and status["session"]==0 and status["userSid"]==sid,"ZTF_SCM_TOKEN")
        try:
            with hold_service_peer(name,image_sha256="0"*64,address=first,live=lambda:True,seconds=4):
                raise AssertionError("Wrong service command accepted")
        except ValueError as exc:
            require(str(exc)=="ZTF_ISSUER_SCM_CONFIG","ZTF_SCM_WRONG_IMAGE")
        with hold_service_peer(name,image_sha256=image_pin,address=first,live=lambda:True,seconds=8) as (signer, verify_service):
            require(signer.pid==status["process"]["pid"] and signer.creation==status["process"]["creation"],
                    "ZTF_SCM_WRONG_PROCESS")
            rejected=False
            decoy_address=PIPE_PREFIX+uuid4().hex
            with LocalPipe(decoy_address) as decoy:
                decoy.begin_accept()
                # This handle is kernel-attributed to the controller, not the SCM service.
                with LocalPipe(decoy_address,client=True) as peer:
                    try:
                        _check(peer,signer,server=True,check=verify_service)
                    except ValueError as exc:
                        require(str(exc)=="ZTF_PROBE_OBSERVER_PIPE_PEER","ZTF_SCM_WRONG_PEER")
                        rejected=True
            require(rejected,"ZTF_SCM_DECOY_ACCEPTED")
            with ThreadPoolExecutor(max_workers=1) as pool, LocalPipe(first,client=True) as channel:
                _check(channel,signer,server=True,check=verify_service)
                parallel=pool.submit(accept_request,listener,signer,observe)
                result=json.loads(request(channel,signer,test))
                require(result==dict(observationSha256=expected,dpapiRoundTrip=True),"ZTF_SCM_ROUNDTRIP")
                channel.send_bytes(b"ACK")
                parallel.result(timeout=11)
        complete=await_record(root/"result"/"complete.json",5)
        require(complete==dict(issuerAcknowledged=True,observerAcknowledged=True,pendingRead=True,
                               pendingWriteDenied=True,consumptionCreated=True,threeProcessHandles=True,terminateRightDenied=True),"ZTF_SCM_COMPLETION")
        require(await_record(root/"result"/"waiting.json",5)=={"acceptPosted":True},"ZTF_SCM_CANCEL_READY")
        stopped=monotonic()
        reply=subprocess.run([str(WINDOWS/"sc.exe"),"stop",name],capture_output=True,timeout=8)
        require(reply.returncode==0,"ZTF_SCM_CONTROL_STOP")
        result=await_record(root/"result"/"cancelled.json",5)
        require(result=={"cancelledBeforeConnection":True} and monotonic()-stopped<8,"ZTF_SCM_CANCEL_RECEIPT")
    print(json.dumps(dict(schema="BKL046_SCM_PIPE_LOOP_RESULT_V1",service=name,session=0,
        clientSession=facts["session"],serviceSidVerified=True,restricted=True,bothPeerHandlesVerified=True,
        bothPipeDirectionsVerified=True,dpapiRoundTrip=True,actualStopDuringAccept=True,
        servicePendingRead=True,servicePendingWriteDenied=True,serviceConsumptionCreated=True,
        scmImagePinVerified=True,foreignPipePeerRefused=True,threeProcessHandles=True,
        terminateRightDenied=True,originalProcessDaclsRestored=True,
        startWithVerifiedImage=True,repeatedStartRefused=True,mismatchedStartRefused=True,actualIssuerPermits=False,pixInsightStarted=False)),flush=True)


def service(name):
    verify_scope(name)
    root=root_for(name)
    dispatch_source=RUNTIME/"service_scm.py"
    require(sha256(dispatch_source.read_bytes()).hexdigest()==SCM_PIN,"ZTF_SCM_DISPATCHER_PIN")
    dispatch=runpy.run_path(str(dispatch_source))["dispatch"]
    dispatch.__globals__["NAME"]=name

    def work(stop):
        try:
            sid=service_sid(name)
            crypt,reality,_=primitives()
            user=subprocess.check_output([str(WINDOWS/"whoami.exe"),"/user","/fo","csv","/nh"],text=True,timeout=4)
            require(reality()==(0,True) and user.strip().split(",")[-1].strip('"')==sid,"ZTF_SCM_SERVICE_IDENTITY")
            config=read(root/"config.json")
            require(set(config)=={"caller","logon","issuer","observer","cancel","pendingSha256","processPeers"} and
                len({config["issuer"],config["observer"],config["cancel"]})==3 and
                config["caller"]["session"]>0,"ZTF_SCM_CONFIGURATION")
            verify_process_peers(config["processPeers"])
            pending=root/"pending"/"request.json"
            raw=pending.read_bytes()
            require(0<len(raw)<=4096 and sha256(raw).hexdigest()==config["pendingSha256"],"ZTF_SCM_PENDING_READ")
            try:
                with pending.open("r+b"):
                    raise ValueError("ZTF_SCM_PENDING_WRITE_PERMITTED")
            except PermissionError:
                pass
            consumed=root/"consumed"/"attempt.json"
            with consumed.open("xb") as stream:
                stream.write(raw)
                stream.flush()
                os.fsync(stream.fileno())
            require(consumed.read_bytes()==raw,"ZTF_SCM_CONSUMPTION_READBACK")
            facts=local_facts()
            caller=ProcessWitness(**config["caller"])
            try:
                with permit_process_observation(self_handle(),config["logon"]), endpoint(config["issuer"],
                    logon=config["logon"],sid=sid,service_is_server=True) as listener, LocalPipe(config["observer"],client=True) as observer:
                    exclusive(root/"result"/"ready.json",dict(process=facts,userSid=sid,restricted=True,session=0))

                    def challenge(raw):
                        value=json.loads(raw)
                        require(set(value)=={"schema","nonce"} and value["schema"]=="BKL046_SCM_PIPE_LOOP_V1" and
                                re.fullmatch(r"[a-f0-9]{32}",value["nonce"]) and wire(value)==raw,"ZTF_SCM_BODY")
                        observed=request(observer,caller,raw)
                        result=json.loads(observed)
                        require(result=={"observationSha256":sha256(raw).hexdigest()},"ZTF_SCM_OBSERVATION")
                        observer.send_bytes(b"ACK")
                        protected=crypt(raw,True)
                        require(bytes(protected)!=raw and bytes(crypt(protected,False))==raw,"ZTF_SCM_DPAPI")
                        return wire(dict(result,dpapiRoundTrip=True))

                    accept_request(listener,caller,challenge)
                exclusive(root/"result"/"complete.json",dict(issuerAcknowledged=True,observerAcknowledged=True,
                    pendingRead=True,pendingWriteDenied=True,consumptionCreated=True,threeProcessHandles=True,terminateRightDenied=True))
                with endpoint(config["cancel"],logon=config["logon"],sid=sid,service_is_server=True) as idle:
                    exclusive(root/"result"/"waiting.json",dict(acceptPosted=True))
                    try:
                        serve_observer(idle,issuer=caller,check=lambda:not stop.is_set(),
                            observe=lambda _:sys.exit("unexpected client"),seconds=120)
                    except ValueError as exc:
                        require(stop.is_set() and str(exc)=="ZTF_PROBE_OBSERVER_PIPE_SCOPE","ZTF_SCM_CANCEL_REASON")
                    else:
                        raise ValueError("ZTF_SCM_CANCEL_MISSING")
                exclusive(root/"result"/"cancelled.json",dict(cancelledBeforeConnection=True))
            finally:
                caller.close()
            stop.set()
        except BaseException as exc:
            exclusive(root/"result"/"error.json",dict(type=type(exc).__name__,reason=str(exc)[:240]))
            raise

    return dispatch(lambda:work)


if __name__=="__main__":
    mode,name=sys.argv[1:]
    require(mode in {"controller","service"},"ZTF_SCM_MODE")
    result={"controller":controller,"service":service}[mode](name)
    sys.exit(result)
