"""Test operator permits with exact signed observations and an ephemeral DPAPI key."""
from base64 import b64decode,b64encode
from contextlib import contextmanager
import json
from os import getpid
from pathlib import Path
import subprocess
import sys
import tempfile
from uuid import uuid4

HERE=Path(__file__).parent
sys.path.insert(0,str(HERE))
from conferma import PIPE_PREFIX,wire
from applicazione import observe_spawn
from canale_osservatore_sonda import ObserverChannel, serve_observer
from fonte_r4 import ProcessWitness,kernel
from pipe_locale import LocalPipe
from rilascio import read_reply
import ctypes as ct
from ctypes import wintypes as w
from hashlib import sha256
from permessi_sonda import ProbeAuthority
from osserva_permesso import bind_probe_observer
from vault_dpapi import NODE,primitives
from vault_sonda import bind_service_probe_vault,bind_vault
from verifica import OPERATION


@contextmanager
def worker(args):
    p=subprocess.Popen([str(NODE),*map(str,args)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    try:
        yield p
    finally:
        p.stdin.close()
        assert p.wait(timeout=5)==0 and not p.stderr.read()


def scenario(root,mode):
    root.mkdir()
    reservation=str(uuid4())
    admission=dict(operation=OPERATION,reservation=reservation,session=2,originalParentPid=100,
                   activeSha256="a"*64,originalSha256="e"*64)
    with worker([HERE/"firma-fixture.cjs"]) as owner, worker([HERE/"osservatore-fixture.cjs"]) as observer, contextmanager_observer() as remote:
        initial=json.loads(owner.stdout.readline())
        external=json.loads(observer.stdout.readline())
        lookup=subprocess.run([str(NODE),"-e","console.log(require(process.argv[1]).directoryIdentity(process.argv[2]))",
            str(HERE/"consumo-sonda.cjs"),str(root)],capture_output=True,check=True)
        config=dict(initial["config"],claimDirectory=str(root),claimIdentity=lookup.stdout.decode().strip())
        public=json.loads(b64decode(config["trustRaw"],validate=True))["operator"]
        secret=bytearray(b64decode(initial.pop("fixtureKey"),validate=True))
        crypt,reality,_=primitives()
        token=reality()
        try:
            sealed=bytes(crypt(secret,True))
        finally:
            secret[:]=bytes(len(secret))
        reads=[]
        calls=[]
        def read_blob():
            reads.append(True)
            return sealed
        def verify_token():
            assert reality()==token
        with worker([HERE/"ponte-sonda.cjs"]) as p:
            claim_owner=ProbeAuthority(p,config,read_live=lambda:admission,read_prepared=None,
                read_close=None,read_exit=None,fetch_packet=None)
            claim=claim_owner.acquire()
            assert claim_owner.bind() and claim_owner.shutdown()
        def request_observation(raw):
            calls.append(json.loads(raw)["request"]["action"])
            if mode=="ordinary":
                return channel(raw)
            if mode=="observerDrift":
                return checked_observation(raw)
            request=dict(pending=b64encode(raw).decode("ascii"),admission=admission,claim=claim,
                wrongDigest=mode=="wrongDigest",expired=mode=="expiredObservation")
            observer.stdin.write(wire(request)+bytes([10]))
            observer.stdin.flush()
            return b64decode(observer.stdout.readline().strip(),validate=True)
        if mode=="ordinary":
            external=read_reply(remote.stdout,5)
        settings=dict(scope=admission,claim=claim,grant_sha256=initial["ownerSha256"],read_live=lambda:admission,
            request_observation=request_observation,observer_public=external["publicKey"],observer_sha256=external["sha256"],
            read_sealed=read_blob,blob_sha256=sha256(sealed).hexdigest(),operator_public=public)
        if mode=="wrongTrust":
            settings["observer_sha256"]="0"*64
        protected_rejected=None
        if mode=="ordinary":
            try:
                bind_service_probe_vault(**settings)
            except ValueError as exc:
                protected_rejected=str(exc)
                assert protected_rejected=="ZTF_VAULT_RESTRICTED_SESSION"
            else:
                raise AssertionError("Interactive token accepted as production service")
        vault=bind_vault(**settings,verify_token=verify_token)
        start=dict(admission,action="START_ORIENTATION_PROBE",scriptSha256="a"*64,argvSha256="b"*64,profileSlot=221,
            claimSha256=claim["claimSha256"])
        close=dict(action="CLOSE_ORIENTATION_PROBE",operation=OPERATION,reservation=reservation,request="testimone",
            session=2,pid=200,hwnd=300,creationFiletime="134402700100000000",observationSha256="b"*64,
            screenshotSha256="a"*64,windowSha256="c"*64,scriptSha256=start["scriptSha256"],claimSha256=claim["claimSha256"])
        proof=dict(close,exitCode=0,windowGone=True,originalHandleVerified=True)
        observation_signature_calls=[]
        def sign_observation(body):
            observation_signature_calls.append(True)
            observer.stdin.write(wire({"body":b64encode(body).decode("ascii")})+bytes([10]))
            observer.stdin.flush()
            return b64decode(observer.stdout.readline().strip(),validate=True)
        def read_start():
            return dict(start,argvSha256="0"*64) if mode=="observerDrift" else dict(start)
        release_request=dict(action="RELEASE_ORIENTATION_PROBE",reservation=reservation,
            observationSha256=close["observationSha256"],claimSha256=claim["claimSha256"],
            proofSha256=sha256(wire(proof)).hexdigest())
        checked_observation=bind_probe_observer(scope=admission,claim=claim,read_live=lambda:admission,
            read_start=read_start,read_close=lambda:close,read_release=lambda:release_request,sign=sign_observation)
        channel=None
        if mode=="ordinary":
            address=PIPE_PREFIX+uuid4().hex
            parent=w.FILETIME()
            unused=[w.FILETIME() for _ in range(3)]
            assert kernel.GetProcessTimes(int(ct.WinDLL("kernel32").GetCurrentProcess()),ct.byref(parent),
                *(ct.byref(item) for item in unused))
            session=w.DWORD()
            assert kernel.ProcessIdToSessionId(getpid(),ct.byref(session))
            pin=dict(pid=getpid(),creation=parent.dwHighDateTime<<32|parent.dwLowDateTime,session=session.value)
            witness=observe_spawn(remote)
            remote.stdin.write(wire(dict(address=address,pin=pin,admission=admission,claim=claim,
                start=start,close=close,release=release_request))+bytes([10]))
            remote.stdin.flush()
            assert read_reply(remote.stdout,5)=={"ready":True}
            wrong_witness=ProcessWitness(**pin)
            try:
                wrong=ObserverChannel(address,observer=wrong_witness,check=lambda:True)
            except ValueError as exc:
                assert str(exc)=="ZTF_PROBE_OBSERVER_PIPE_PEER"
            else:
                wrong.close()
                raise AssertionError("Mismatched server was accepted")
            finally:
                wrong_witness.close()
            assert read_reply(remote.stdout,5)=={"ready":True}
            channel=ObserverChannel(address,observer=witness,check=lambda:admission["reservation"]==reservation)
        reason=None
        release=None
        with worker([HERE/"ponte-sonda.cjs","--issuer"]) as issuer_process, worker([HERE/"ponte-sonda.cjs"]) as verify_process:
            issuer=ProbeAuthority(issuer_process,config,read_live=lambda:admission,read_prepared=lambda:start,
                read_close=lambda:close,read_exit=lambda:proof,fetch_packet=None,vault=vault)
            verifier=ProbeAuthority(verify_process,config,read_live=lambda:admission,read_prepared=lambda:start,
                read_close=lambda:close,read_exit=lambda:proof,fetch_packet=issuer.issue)
            assert issuer.join(claim) and verifier.join(claim)
            try:
                permit=verifier.authorize_start(start)
                assert verifier.consume_start(permit,start)
                permit=verifier.authorize_close(close)
                assert verifier.consume_close(permit,close)
                release=verifier.authorize_release(proof)
                assert issuer.shutdown() and verifier.shutdown()
            except ValueError as exc:
                reason=str(exc)
                # The failing bridge is fenced. The other bridge exits on EOF.
        if mode=="ordinary":
            channel.close()
            witness.close()
            assert read_reply(remote.stdout,5)=={"signatures":3}
            assert reason is None and release["action"]=="RELEASE_ORIENTATION_PROBE" and len(reads)==len(calls)==3
        else:
            assert reason=={"wrongDigest":"ZTF_PROBE_OBSERVER_SCOPE","expiredObservation":"ZTF_PROBE_OBSERVER_TIME",
                "wrongTrust":"ZTF_PROBE_OBSERVER_KEY_PIN","observerDrift":"ZTF_PROBE_OBSERVER_EVIDENCE"}[mode],reason
            assert not reads and calls==["START_ORIENTATION_PROBE"]
        return dict(case=mode,reason=reason,vaultReads=len(reads),observationCalls=calls,released=release is not None,
                    protectedTokenRefused=protected_rejected,observerSignatures=3 if mode=="ordinary" else len(observation_signature_calls))


@contextmanager
def contextmanager_observer():
    p=subprocess.Popen([sys.executable,"-I","-S","-B",str(Path(__file__)),"observer"],
        stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    try:
        yield p
    finally:
        p.stdin.close()
        assert p.wait(timeout=8)==0,p.stderr.read().decode()


def observer_process():
    calls=[]
    with worker([HERE/"osservatore-fixture.cjs"]) as node:
        external=json.loads(node.stdout.readline())
        print(json.dumps(external),flush=True)
        setup=sys.stdin.buffer.readline()
        if not setup:
            return
        data=json.loads(setup)
        issuer=ProcessWitness(**data["pin"])

        def sign(body):
            node.stdin.write(wire({"body":b64encode(body).decode("ascii")})+bytes([10]))
            node.stdin.flush()
            calls.append(True)
            return b64decode(node.stdout.readline().strip(),validate=True)

        def prepare(pipe):
            pipe.begin_accept()
            print('{"ready":true}',flush=True)

        try:
            # The first client rejects the intentionally mismatched server identity.
            with LocalPipe(data["address"]) as pipe:
                prepare(pipe)
                pipe.accept(4)
                try:
                    pipe.poll(4)
                except (OSError,ValueError):
                    pass
            observe=bind_probe_observer(scope=data["admission"],claim=data["claim"],
                read_live=lambda:data["admission"],read_start=lambda:data["start"],read_close=lambda:data["close"],
                read_release=lambda:data["release"],sign=sign)
            with LocalPipe(data["address"]) as pipe:
                prepare(pipe)
                serve_observer(pipe,issuer=issuer,check=lambda:True,observe=observe,seconds=15)
            print(json.dumps({"signatures":len(calls)}),flush=True)
        finally:
            issuer.close()


if sys.argv[1:]==["observer"]:
    observer_process()
    sys.exit()

with tempfile.TemporaryDirectory(prefix="orientation-vault-",dir=HERE) as name:
    cases=[scenario(Path(name)/mode,mode) for mode in ("ordinary","wrongDigest","expiredObservation","wrongTrust","observerDrift")]
print(json.dumps(dict(cases=cases,actualDpapi=True,separateObserverKeyAndProcess=True,
    separateIssuerAndVerifier=True,windowsNamedPipeObserver=True,foreignServerRefused=True,fixtureEd25519=True,realProtectedIssuer=False,
    pixInsightStarted=False,nativeAdmission=False)))
