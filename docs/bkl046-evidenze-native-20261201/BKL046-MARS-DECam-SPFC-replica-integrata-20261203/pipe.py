"""Replay the scoped SPFC verifier over a real Qt to Win32 pipe with NTFS custody."""
from hashlib import sha256
from pathlib import Path
import sys


HERE = Path(__file__).parent
BASE = Path("O:/BKL046-MARS-DECam-SPFC-verificatore-collegato-20261203")

WITNESS = r"""
import json
from hashlib import sha256
import sys
sys.path.insert(0,sys.argv[1])
from PySide6.QtCore import QCoreApplication,QFile,QIODevice
app=QCoreApplication([])
device=QFile(sys.argv[2])
flags=QIODevice.OpenModeFlag.ReadWrite|QIODevice.OpenModeFlag.ExistingOnly|QIODevice.OpenModeFlag.Unbuffered
assert device.open(flags),device.errorString()
claim=sys.stdin.buffer.readline().rstrip(b"\n")
assert device.write(claim)==len(claim) and device.flush(),device.errorString()
prefix=bytes(device.read(4))
if prefix:
    count=int(prefix,16)
    assert 0<count<=2048
    raw=bytearray()
    while len(raw)<count:
        chunk=bytes(device.read(count-len(raw)))
        assert chunk
        raw.extend(chunk)
    message=json.loads(raw)
    assert message["claimSha256"]==sha256(claim).hexdigest()
    report=dict(response=True,proof=message["proof"])
else:
    report=dict(response=False)
device.close()
print(json.dumps(report),flush=True)
"""

TRIAL = r"""
    qt=pinned_qt
    def test(root, product, failure):
        from contextlib import ExitStack
        import subprocess
        endpoint=r"\\.\pipe\BKL046-MARS-PIPE-"+uuid4().hex
        run=root/str(uuid4())
        run.mkdir()
        path=run/"stage-1-calibrated.xisf"
        path.write_bytes(product)
        with ExitStack() as stack:
            stack.callback(run.rmdir)
            stack.callback(path.unlink)
            listener=stack.enter_context(local_pipe(endpoint))
            listener.begin_accept()
            proc=subprocess.Popen([sys.executable,"-I","-S","-B","-u","-c",witness_code,str(qt.RUNTIME),endpoint],
                                   stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
            stack.callback(qt.stop,proc)
            stack.callback(proc.stderr.close)
            stack.callback(proc.stdout.close)
            stack.callback(proc.stdin.close)
            process=stack.enter_context(qt.identity(proc.pid))
            facts=process.observe()
            scope=dict(operation=OPERATION,reservation=run.name,session=facts["session"],request=uuid4().hex)
            slots={field:uuid4().hex for field in ("Orion","M20")}
            slot=dict(scope,field="Orion",invocation=slots["Orion"])
            active=True
            def fixture_live(_):
                return active and proc.poll() is None
            ledger=registry.ArtifactIdentityLedger(run,scope=scope,invocations=slots,assert_live=fixture_live)
            holder=cust.HeldArtifacts(run,scope=scope,invocations=slots,safe_path=safe,api=api,
                                      assert_live=fixture_live,attested_identity=ledger.read_identity)
            def release_fixture():
                listener.close()
                if proc.poll() is None:
                    qt.stop(proc)
                holder.release_original(lambda seen:seen==scope and proc.poll() is not None)
            stack.callback(release_fixture)
            descriptor=qt.DESCRIPTOR
            nonce=uuid4().hex
            base=dict(scope,nonce=nonce,descriptorSha256=descriptor)
            claim=pipe.canonical(dict(slot,nonce=nonce,descriptorSha256=descriptor,
                                      schema="BKL046_DECAM_SPFC_CUSTODY_REQUEST_V1",
                                      byteLength=len(product),xisfSha256=digest(product)))
            peer=original_peer(process,launch_facts=facts,scope=base,assert_admitted=fixture_live)
            duplex=pipe.SpfcDuplex(listener,peer,custody=holder,verify_product=verify,nonce=nonce,
                                   descriptor_sha256=descriptor,artifact_inventory=ledger)
            qt.transmit(proc,claim)
            started=monotonic()
            outcome=None
            try:
                assert duplex.before_reply(slot,started+2) is True
                outcome="PROOF_PUBLISHED"
            except ValueError as exc:
                outcome=str(exc)
            elapsed=monotonic()-started
            if outcome==failure:
                try:
                    duplex.before_reply(slot,monotonic()+2)
                except ValueError as exc:
                    assert str(exc)=="DECAM_SPFC_PIPE_ORDER",exc
                else:
                    raise AssertionError("Rejected artifact may be retried")
            listener.close()
            output,errors=proc.communicate(timeout=7)
            assert proc.returncode==0,errors.decode(errors="replace")
            got=json.loads(output)
            assert outcome==(failure or "PROOF_PUBLISHED"),(outcome,failure)
            assert got["response"]==(failure is None),got
            if failure is None:
                proof=got["proof"]
                assert proof["samplesCompared"]==8376324 and proof["xisfSha256"]==digest(product)
            return dict(outcome=outcome,proofObservedByQt=got["response"],seconds=elapsed,
                        **({"proof":got["proof"]} if got["response"] else {}))
"""


def main():
    source=(BASE/"collauda.py").read_bytes()
    if sha256(source).hexdigest()!="7e951db1898b943f8d825b46a6a608c0a6debecc0dc16344f6161eeca27daaa0":
        raise ValueError("Frozen NTFS replay differs")
    source=source.decode("utf-8-sig").replace("\r\n","\n")
    start=source.index("    def test(root, product, failure):")
    end=source.index("    with TemporaryDirectory(",start)
    source=source[:start]+TRIAL+"\n"+source[end:]
    source=source.replace("transportSimulated=True","realQtWin32Transport=True,admissionFixture=True")
    source=source.replace(
        "    import numpy as np\n",
        '''    import numpy as np
    pinned_qt=module(physical/"BKL046-MARS-DECam-Qt-bifase-20261203"/"collauda.py",
                     "5d12feb5f6eeaead1afa803918b76c0e6ed9716c8fc20e15bc8ece3cf70d1474","qt_pipe_fixture")
    local_pipe=module(physical/"BKL046-MARS-DECam-attesta-mailbox-20261203"/"pipe_locale.py",
                      "5e05286da8fc0c27782b04a3c18153adadbee86e0f273ee30dd28a0598e06a2d","spfc_local_pipe").LocalPipe
    original_peer=module(physical/"BKL046-MARS-DECam-SPFC-pipe-20261203"/"attesta.py",
                      "59d53120920a94e058340020b2aed63a28b6609a1e5a06b98240b3053cb82587","spfc_original_peer").OriginalPeer
''',1)
    path=BASE/"verifica_prodotto.py"
    if sha256(path.read_bytes()).hexdigest()!="8c56b34164f8410293609be29fd6bb87bc9dd0888a434f6e89070bb761f5fcef":
        raise ValueError("Frozen product callback differs")
    sys.path.insert(0,str(BASE))
    exec(compile(source,str(BASE/"collauda.py"),"exec"),
         dict(__name__="__main__",__file__=str(HERE/"pipe.py"),witness_code=WITNESS))


if __name__=="__main__":
    main()


