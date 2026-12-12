from contextlib import ExitStack
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from uuid import uuid4

BASE=Path("O:/")
RUNTIME=Path("C:/Program Files/DSG-MARS-UI-v11/qt-runtime")
STATE=Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1/state/active.json")
DESCRIPTOR="87de96a7244cae86df004de20f01e372c4c9ccc5421d292d11b8cec9c3fe5b32"
OPERATION="BKL046_MARS_DECAM_REFERENCE_DIAGNOSTIC_001"

def load(name, relative, pin):
    path=BASE/relative
    raw=path.read_bytes()
    assert sha256(raw).hexdigest()==pin
    namespace={"__name__":name,"__file__":str(path)}
    exec(compile(raw,str(path),"exec"),namespace)
    return namespace

local_pipe=load("bounded_pipe","BKL046-MARS-DECam-pipe-locale-v350/pipe_locale.py",
                "0d802ff8cd51d35d32d05c42334aae0badb7547b2a818b7da8ad4ad912b631dd")["LocalPipe"]
api=load("peer_attestation","BKL046-MARS-DECam-attestazione-processo-v348/attesta.py",
         "e985d58a6109d0cbf77ab4091699db17b513c905407c5fd8c39b8aa9bb42c45c")
identity=load("process_identity","BKL046-MARS-roundtrip-padre-figlio-v1/identita.py",
              "3ec43f484c239bdf6d002d1b455fb033baee84c1ba13a2bf324aa92703c15eca")["LiveProcess"]
QFILE_CLIENT=r"""
import sys
sys.path.insert(0,sys.argv[1])
from PySide6.QtCore import QCoreApplication, QFile, QIODevice
app=QCoreApplication([])
pipe=QFile(sys.argv[2])
flags=QIODevice.OpenModeFlag.ReadWrite|QIODevice.OpenModeFlag.ExistingOnly|QIODevice.OpenModeFlag.Unbuffered
assert pipe.open(flags),pipe.errorString()
for line in sys.stdin.buffer:
    if line==b"finish\n": break
    frame=bytes.fromhex(line.decode())
    assert pipe.write(frame)==len(frame),pipe.errorString()
    assert pipe.flush(),pipe.errorString()
pipe.close()
"""

def transmit(child, data):
    child.stdin.write(data+b"\n")
    child.stdin.flush()

def stop(child):
    if child.poll() is None:
        child.kill()
        child.wait(timeout=5)

def trial(case):
    endpoint=r"\\.\pipe\BKL046-MARS-PIPE-"+uuid4().hex
    with ExitStack() as stack:
        pipe=stack.enter_context(local_pipe(endpoint))
        child=subprocess.Popen([sys.executable,"-I","-S","-B","-u","-c",QFILE_CLIENT,str(RUNTIME),endpoint],
                               stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
        stack.callback(stop,child)
        held=stack.enter_context(identity(child.pid))
        original=held.observe()
        assert original["session"]>0
        scope=dict(operation=OPERATION,reservation=str(uuid4()),session=original["session"],
                   request=uuid4().hex,nonce=uuid4().hex,descriptorSha256=DESCRIPTOR)
        allowed=True
        witness=api["OriginalPeer"](held,launch_facts=original,scope=scope,assert_admitted=lambda _:allowed)
        connection=pipe.accept(4)
        peer_before=witness._peer_pid(connection)
        assert peer_before==child.pid
        def frame(field,sequence,nonce=None):
            reply=sha256(field.encode()).hexdigest()
            body=dict(scope,field=field,invocation=field+"-fixture",sequence=sequence,replySha256=reply,
                      schema="BKL046_DECAM_ORIGINAL_OUTPUT_FRAME_V1")
            if nonce is not None:
                body["nonce"]=nonce
            return api["encode"](body),reply
        orion,reply=frame("Orion",1)
        transmit(child,orion.hex().encode())
        assert witness.authenticate(connection,field="Orion",invocation="Orion-fixture",reply_sha256=reply,
                                    seconds=2)==sha256(orion).hexdigest()
        allowed=case!="admission-lost"
        m20,reply=frame("M20",2,"0"*32 if case=="wrong-nonce" else None)
        transmit(child,m20.hex().encode())
        try:
            proof=witness.authenticate(connection,field="M20",invocation="M20-fixture",reply_sha256=reply,seconds=2)
        except ValueError as exc:
            outcome=str(exc)
            expected={"admission-lost":"DECAM_PIPE_ADMISSION","wrong-nonce":"DECAM_PIPE_FRAME_BINDING"}
            assert outcome==expected[case],outcome
        else:
            assert case=="success" and proof==sha256(m20).hexdigest()
            outcome="FRAME_VERIFIED"
        assert witness._peer_pid(connection)==peer_before and held.observe()==original
        transmit(child,b"finish")
        assert child.wait(timeout=5)==0,child.stderr.read().decode(errors="replace")
        return {"case":case,"orion":"FRAME_VERIFIED","m20":outcome,"sameOriginalPidAndConnection":True}

def main():
    before=STATE.read_bytes()
    rows=[trial(case) for case in ("success","wrong-nonce","admission-lost")]
    assert STATE.read_bytes()==before
    print(json.dumps({"cases":rows,"activeSha256":sha256(before).hexdigest(),"nativePixInsight":False,
                      "canonicalAdmissionRequested":False,"pjsrTransportVerified":False},sort_keys=True))

if __name__=="__main__":
    main()