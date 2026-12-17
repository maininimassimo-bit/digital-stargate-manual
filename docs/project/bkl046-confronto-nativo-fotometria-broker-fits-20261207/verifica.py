"""Run the protected file broker through real Windows subprocess pipes."""
from contextlib import contextmanager
import ctypes as ct
from ctypes import wintypes as w
from hashlib import file_digest
import json
import os
from pathlib import Path
from queue import Empty, Queue
import subprocess as sp
import sys
from tempfile import TemporaryDirectory
from threading import Thread
from uuid import uuid4

sys.path.insert(0,str(Path(__file__).resolve().parent))
from fonte_r4 import INVALID, kernel, open_record


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def identity_args():
    times, session = [w.FILETIME() for _ in range(4)], w.DWORD()
    current = kernel.GetCurrentProcess
    current.restype = w.HANDLE
    require(kernel.GetProcessTimes(current(),*(ct.byref(it) for it in times))
            and kernel.ProcessIdToSessionId(os.getpid(),ct.byref(session)), "CALLER_IDENTITY")
    creation = (times[0].dwHighDateTime << 32) | times[0].dwLowDateTime
    return tuple(map(str,(os.getpid(),creation,session.value)))


def exchange(process, payload):
    process.stdin.write(json.dumps(payload)+"\n")
    process.stdin.flush()
    reply = Queue()
    Thread(target=lambda:reply.put(process.stdout.readline()),daemon=True).start()
    try:
        row=reply.get(timeout=12)
    except Empty as error:
        raise TimeoutError("BROKER_RESPONSE") from error
    require(bool(row),"BROKER_EXITED")
    return json.loads(row)


@contextmanager
def launch(root, scratch, scope):
    broker = Path(__file__).with_name("broker.py")
    with sp.Popen([sys.executable,"-I","-S","-B",str(broker),str(root),str(scratch),*identity_args()],
                  text=True,encoding="utf-8",stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE) as process:
        try:
            require(exchange(process,{"command":"init",**scope}) == {"status":"ready"},"BROKER_NOT_READY")
            yield process
        finally:
            if process.poll() is None:
                if not process.stdin.closed:
                    process.stdin.close()
                process.wait(timeout=12)
            require(not any(scratch.iterdir()),"BROKER_LEFT_TEMPORARY_FITS")


def verify_files(response, pins, scratch):
    require(response["status"] == "held" and set(response["files"]) == set(pins),"BROKER_FILES")
    for role, row in response["files"].items():
        target = Path(row["path"])
        require(target.parent == scratch and row["fitsSha256"] == pins[role],"BROKER_PATH")
        with open_record(target) as reader:
            require(file_digest(reader,"sha256").hexdigest() == pins[role],"BROKER_FITS_BYTES")
        handle=kernel.CreateFileW(str(target),0x40000000,7,None,3,0x00200000,None)
        if handle != INVALID:
            kernel.CloseHandle(handle)
            raise ValueError("BROKER_FITS_WRITABLE")
        require(ct.get_last_error() == 32,"BROKER_SHARING_ERROR")


def main(root, lab):
    manifest=json.loads((root/"BKL046-Confronto-Nativo-Fotometria-Ingressi-20261207"/"manifest.json").read_bytes())
    scope=dict(reservation=str(uuid4()),request=uuid4().hex)
    jobs=[dict(command="hold",field=field,visit=visit,pins={
          "science":rows["sciimg"]["fitsSha256"],"mask":rows["mskimg"]["fitsSha256"]},**scope)
          for field in ("orion","m20") for visit,rows in manifest[field]["exposures"].items()]
    with TemporaryDirectory(prefix="broker-",dir=lab) as work:
        scratch=Path(work)
        with launch(root,scratch,scope) as child:
            for job in jobs:
                result=exchange(child,job)
                verify_files(result,job["pins"],scratch)
                context=dict(exchange=result["exchange"],**scope)
                require(exchange(child,dict(command="validate",**context)) ==
                        dict(status="valid",exchange=result["exchange"]),"BROKER_VALIDATION")
                require(exchange(child,dict(command="release",**context)) ==
                        dict(status="released",exchange=result["exchange"]),"BROKER_RELEASE")
                require(not any(scratch.iterdir()),"BROKER_RELEASE_RESIDUE")
            require(exchange(child,dict(command="finish",**scope))==dict(status="finished",visits=14)
                    and child.wait(timeout=12)==0,"BROKER_FINISH")
        for mutation, code in ((dict(request=uuid4().hex),"BROKER_SCOPE"),
                               (dict(pins={"science":"0"*64}),"BROKER_FITS_PIN")):
            with launch(root,scratch,scope) as child:
                require(exchange(child,{**jobs[0],**mutation})==dict(status="failed",reason=code)
                        and child.wait(timeout=12)==9,"BROKER_UNEXPECTED_MUTATION_RESPONSE")
        with launch(root,scratch,scope) as child:
            result=exchange(child,jobs[0])
            verify_files(result,jobs[0]["pins"],scratch)
            wrong=dict(command="release",exchange=uuid4().hex,**scope)
            require(exchange(child,wrong)==dict(status="failed",reason="BROKER_EXCHANGE")
                    and child.wait(timeout=12)==9,"BROKER_UNEXPECTED_EXCHANGE_RESPONSE")
        with launch(root,scratch,scope) as child:
            result=exchange(child,jobs[0])
            verify_files(result,jobs[0]["pins"],scratch)
            child.stdin.close()
            require(child.wait(timeout=12)==0,"BROKER_EOF_EXIT")
    return dict(visits=len(jobs),fits=2*len(jobs),wrongScopesRejected=3,
                disconnectCleanupVerified=True,realPipe=True,pixInsightStarted=False,
                canonicalAdmissionRequested=False)


if __name__ == "__main__":
    report=main(Path(sys.argv[1]),Path(sys.argv[2]))
    with Path(sys.argv[3]).open("xb") as stream:
        stream.write((json.dumps(report,indent=2,sort_keys=True)+"\n").encode())
    print(json.dumps(report))
