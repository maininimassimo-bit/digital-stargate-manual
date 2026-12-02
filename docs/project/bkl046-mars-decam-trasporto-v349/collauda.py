from concurrent.futures import ThreadPoolExecutor, TimeoutError
from contextlib import ExitStack
from hashlib import sha256
import json
from multiprocessing.connection import Client, Listener
from pathlib import Path
import subprocess
import sys
from uuid import uuid4

here=Path(__file__).parent
runtime=Path("C:/Program Files/DSG-MARS-UI-v11/qt-runtime")
prior=Path("O:/BKL046-MARS-DECam-attestazione-processo-v348/attesta.py")
helper=Path("O:/BKL046-MARS-roundtrip-padre-figlio-v1/identita.py")
r4=Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1/coordinator.py")
def load(path,pin,name):
    raw=Path(path).read_bytes()
    assert sha256(raw).hexdigest()==pin
    ns={"__name__":name,"__file__":str(path)}
    exec(compile(raw,str(path),"exec"),ns)
    return ns
api=load(helper,"3ec43f484c239bdf6d002d1b455fb033baee84c1ba13a2bf324aa92703c15eca","identity_probe")
peer=load(prior,"e985d58a6109d0cbf77ab4091699db17b513c905407c5fd8c39b8aa9bb42c45c","pipe_probe")
coord=load(r4,"d09aab4e9e1d20841503dbd6f4a520b7a2d4b738eeb06adecd339f7cf59b2335","coordinator_readonly")
registry=r4.parent/"state/active.json"
before=registry.read_bytes()

child=here/"testimone_qt.py"
def run(mode):
    address=r"\\.\pipe\BKL046-MARS-QT-TEST-"+uuid4().hex
    with ExitStack() as stack:
        listener=stack.enter_context(Listener(address,family="AF_PIPE"))
        process=subprocess.Popen([sys.executable,"-I","-S","-B","-u",str(child),str(runtime),address,mode],
                                 stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        def finish():
            if process.poll() is None:
                process.kill()
                process.wait(timeout=5)
        stack.callback(finish)
        held=stack.enter_context(api["LiveProcess"](process.pid))
        original=held.observe()
        assert original["session"]>0
        scope={"operation":"BKL046_MARS_DECAM_REFERENCE_DIAGNOSTIC_001","reservation":str(uuid4()),
               "session":original["session"],"request":uuid4().hex,"nonce":uuid4().hex,
               "descriptorSha256":"87de96a7244cae86df004de20f01e372c4c9ccc5421d292d11b8cec9c3fe5b32"}
        reply=sha256(b"synthetic-orion").hexdigest()
        body=dict(scope,field="Orion",invocation="Orion-fixture",sequence=1,replySha256=reply,
                  schema="BKL046_DECAM_ORIGINAL_OUTPUT_FRAME_V1")
        frame=peer["encode"](body)
        process.stdin.write(frame.hex().encode()+b"\n")
        process.stdin.flush()
        with ThreadPoolExecutor(max_workers=1) as pool:
            incoming=pool.submit(listener.accept)
            try:
                connection=incoming.result(timeout=3)
            except TimeoutError:
                # The test runner can unblock its private listener without accepting evidence.
                with Client(address,family="AF_PIPE"):
                    incoming.result(timeout=3).close()
                process.stdin.close()
                assert process.wait(timeout=6)==0,process.stderr.read()
                observed=json.loads(process.stdout.read())
                assert observed["kind"]=="open-failed",observed
                return dict(mode=mode,result="NO_PIPE_CONNECTION",qtError=observed["error"])
        with connection:
            pid=__import__("ctypes").c_ulong()
            import ctypes as ct
            lib=ct.WinDLL("kernel32",use_last_error=True)
            fn=lib.GetNamedPipeClientProcessId
            fn.argtypes=[ct.c_void_p,ct.POINTER(ct.c_ulong)]
            fn.restype=ct.c_int
            assert fn(connection.fileno(),ct.byref(pid))
            lineage=None
            candidate=held
            facts=original
            if mode=="qprocessHelper":
                actual_pid=pid.value
                lineage=coord["toolhelp"]()[actual_pid][1]
                assert lineage==original["pid"]
                candidate=stack.enter_context(api["LiveProcess"](actual_pid))
                facts=candidate.observe()
                assert facts["session"]==original["session"] and facts["exe"]==original["exe"]
                assert int(facts["creationFiletime"])>int(original["creationFiletime"])
            assert pid.value==facts["pid"]
            def live(_):
                return held.observe()==original and (lineage is None or
                    coord["toolhelp"]()[facts["pid"]][1]==original["pid"])
            authority=peer["OriginalPeer"](candidate,launch_facts=facts,scope=scope,assert_admitted=live)
            try:
                proof=authority.authenticate(connection,field="Orion",invocation="Orion-fixture",reply_sha256=reply,seconds=.8)
            except (OSError, EOFError, ValueError) as exc:
                result={"mode":mode,"result":"NO_VALID_FRAME","error":str(exc)}
            else:
                assert proof==sha256(frame).hexdigest()
                connection.send_bytes(b"fixture-ack")
                result={"mode":mode,"result":"FRAME_VERIFIED","peerIsOriginal":candidate is held,
                        "peerDirectChildOfOriginal":lineage is not None}
        process.stdin.write(b"finish\n")
        process.stdin.flush()
        assert process.wait(timeout=7)==0,process.stderr.read()
        return result

result={"schema":"BKL046_MARS_DECAM_QT_PIPE_WITNESS_V1",
        "cases":[run(mode) for mode in ("qfile","qprocessHelper")],
        "pjsrTransportVerified":False,"pixInsightStarted":False,"canonicalAdmissionRequested":False}
assert registry.read_bytes()==before
raw=(json.dumps(result,sort_keys=True,indent=2)+"\n").encode()
with Path(sys.argv[1]).open("xb") as f:
    f.write(raw)
print(raw.decode())