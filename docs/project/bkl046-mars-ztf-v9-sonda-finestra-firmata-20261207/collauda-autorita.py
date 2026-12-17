"""Exercise the actual orientation authority with separately generated signing keys."""
from base64 import b64decode
from contextlib import contextmanager
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from uuid import uuid4

HERE=Path(__file__).parent
sys.path.insert(0,str(HERE))
from conferma import wire
from permessi_sonda import ProbeAuthority
from verifica import OPERATION

NODE=sys.argv[1]


@contextmanager
def worker(path):
    process=subprocess.Popen([NODE,str(path)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    try:
        yield process
    finally:
        process.stdin.close()
        assert process.wait(timeout=5)==0 and not process.stderr.read()


def scenario(root,mode):
    root.mkdir()
    reservation=str(uuid4())
    admission=dict(operation=OPERATION,reservation=reservation,session=2,originalParentPid=100,
                   activeSha256="a"*64,originalSha256="f"*64)
    with worker(HERE/"firma-fixture.cjs") as signer:
        initial=json.loads(signer.stdout.readline())
        directory=str(root)
        probe=subprocess.run([NODE,"-e","console.log(require(process.argv[1]).directoryIdentity(process.argv[2]))",
            str(HERE/"consumo-sonda.cjs"),directory],capture_output=True,check=True)
        config=dict(initial["config"],claimDirectory=directory,claimIdentity=probe.stdout.decode().strip())
        prepared=close=exit_proof=None
        drift=False
        permits=[]
        def read():
            return dict(admission,activeSha256="0"*64) if drift else admission

        def packet(request):
            sent=dict(request)
            if mode=="wrongOperation" and sent["action"]=="START_ORIENTATION_PROBE":
                sent["operation"]="BKL046_MARS_ZTF_ORION_M20_PAIR_SPFC_MGC"
            signer.stdin.write(wire(dict(request=sent,claim=claim["claimSha256"],expired=mode=="expired",
                foreignRole=mode=="wrongPermitSigner"))+bytes([10]))
            signer.stdin.flush()
            permits.append(sent["action"])
            return b64decode(signer.stdout.readline().strip(),validate=True)

        def create(proc):
            return ProbeAuthority(proc,config,read_live=read,read_prepared=lambda:prepared,
                read_close=lambda:close,read_exit=lambda:exit_proof,fetch_packet=packet)

        if mode=="forgedRq":
            config["rqRaw"]=initial["foreignRq"]
            with worker(HERE/"ponte-sonda.cjs") as p:
                try:
                    create(p)
                except ValueError as exc:
                    assert str(exc)=="ZTF_PROBE_AUTH_RQ"
                    assert not list(root.iterdir())
                    return dict(case=mode,reason=str(exc),released=False,keyRead=False)
                raise AssertionError("RQ not checked")
        with worker(HERE/"ponte-sonda.cjs") as p:
            controller=create(p)
            claim=controller.acquire()
            if mode!="unbound":
                assert controller.bind()
            assert controller.shutdown()

        action="START_ORIENTATION_PROBE"
        prepared=dict(admission,action=action,scriptSha256="e"*64,argvSha256="c"*64,
            profileSlot=221,claimSha256=claim["claimSha256"])
        close=dict(action="CLOSE_ORIENTATION_PROBE",operation=OPERATION,reservation=reservation,request="testimone",
            session=2,pid=200,hwnd=300,creationFiletime="134402700100000000",observationSha256="b"*64,
            screenshotSha256="a"*64,windowSha256="c"*64,scriptSha256=prepared["scriptSha256"],claimSha256=claim["claimSha256"])
        exit_proof=dict(close,exitCode=0,windowGone=True,originalHandleVerified=True)
        expected=dict(unbound="MARS_CLAIM_MISSING",wrongOperation="ZTF_PROBE_AUTH_PERMIT_SCOPE",
            wrongPermitSigner="MARS_AUTH_SIGNATURE",expired="ZTF_PROBE_AUTH_PERMIT_TIME",
            runtimeDrift="ZTF_PROBE_AUTH_DRIFT",differentFrame="ZTF_PROBE_AUTH_CLOSE",
            foreignExit="ZTF_PROBE_AUTH_EXIT",replay="ZTF_PROBE_AUTH_ORDER")
        with worker(HERE/"ponte-sonda.cjs") as p:
            verifier=create(p)
            try:
                assert verifier.join(claim)
                start=verifier.authorize_start(prepared)
                assert verifier.consume_start(start,prepared)
                if mode=="runtimeDrift":
                    drift=True
                actual_close=dict(close,screenshotSha256="0"*64) if mode=="differentFrame" else close
                end=verifier.authorize_close(actual_close)
                assert verifier.consume_close(end,actual_close)
                if mode=="foreignExit":
                    exit_proof=dict(exit_proof,exitCode=1)
                result=verifier.authorize_release(dict(close,exitCode=0,windowGone=True,originalHandleVerified=True))
                assert result==dict(action="RELEASE_ORIENTATION_PROBE",reservation=reservation,
                    claimSha256=claim["claimSha256"],observationSha256=close["observationSha256"])
                if mode=="replay":
                    verifier.authorize_release(exit_proof)
                assert verifier.shutdown()
                return dict(case=mode,reason=None,released=True,syntheticPermitCount=len(permits))
            except ValueError as exc:
                assert str(exc)==expected[mode],(mode,str(exc))
                return dict(case=mode,reason=str(exc),released=False,syntheticPermitCount=len(permits))


with tempfile.TemporaryDirectory(prefix="orientation-authority-",dir=HERE) as name:
    cases=[scenario(Path(name)/mode,mode) for mode in ("ordinary","forgedRq","unbound","wrongOperation",
        "wrongPermitSigner","expired","runtimeDrift","differentFrame","foreignExit","replay")]
print(json.dumps(dict(cases=cases,fixtureEd25519=True,actualExclusiveEnrollmentFiles=True,
    realProtectedIssuer=False,pixInsightStarted=False,nativeAdmission=False)))
