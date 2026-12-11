"""Run the existing framed protocol with real Windows duplex pipes and FITS holds."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import file_digest,sha256
import json
from multiprocessing import Pipe
from pathlib import Path
import sys
import tempfile
from uuid import uuid4

sys.path.insert(0,str(Path(__file__).resolve().parent))
from canale_scientifico import wire
from fonte_r4 import open_record
from canale_fotometria import serve_photometry


def need(ok,reason):
    if not ok:
        raise ValueError(reason)


class Client:
    def __init__(self,stream,scope,token):
        self.stream,self.scope,self.token=stream,scope,token
        self.sequence=0

    def send(self,action,detail,*,scope=None,bad_digest=False):
        self.sequence+=1
        raw=wire(dict(action=action,scope=self.scope if scope is None else scope,detail=detail))
        pin=sha256(raw).hexdigest()
        self.stream.send_bytes(wire(dict(schema="BKL046_ZTF_PHOTOMETRY_REQUEST_V1",
            seq=self.sequence,byteLength=len(raw),sha256="0"*64 if bad_digest else pin)))
        for offset in range(0,len(raw),1024):
            self.stream.send_bytes(raw[offset:offset+1024])
        return pin

    def call(self,action,detail):
        pin=self.send(action,detail)
        need(self.stream.poll(12),"CLIENT_RESPONSE_TIMEOUT")
        raw=self.stream.recv_bytes(2052)
        need(int(raw[:4],16)==len(raw)-4,"CLIENT_RESPONSE_LENGTH")
        body=json.loads(raw[4:])
        need(body["schema"]=="BKL046_ZTF_PHOTOMETRY_REPLY_V1" and body["seq"]==self.sequence
             and body["token"]==self.token and body["requestSha256"]==pin,"CLIENT_RESPONSE_PIN")
        return body["result"]


def run(root,lab):
    manifest=json.loads((root/"BKL046-Confronto-Nativo-Fotometria-Ingressi-20261207/manifest.json").read_bytes())
    scope=dict(operation="BKL046_NATIVE_PHOTOMETRY_COMPARISON",reservation=str(uuid4()),request=uuid4().hex)
    token=uuid4().hex+uuid4().hex
    jobs=[dict(field=field,visit=visit,pins={role:values[key]["fitsSha256"]
          for role,key in (("science","sciimg"),("mask","mskimg"))})
          for field in ("orion","m20") for visit,values in manifest[field]["exposures"].items()]
    with tempfile.TemporaryDirectory(dir=lab,prefix="pipe-") as work, ThreadPoolExecutor(max_workers=1) as pool:
        scratch=Path(work)
        def start(live):
            host,peer=Pipe()
            def serve():
                with host:
                    return serve_photometry(host,root,scratch,scope,token,lambda current:live[0] and current==scope)
            return Client(peer,scope,token),pool.submit(serve)

        def expect_failure(future, reason):
            try:
                future.result(timeout=12)
            except ValueError as error:
                need(str(error)==reason,"PIPE_WRONG_REFUSAL:"+str(error))
            else:
                raise ValueError("PIPE_DID_NOT_REFUSE:"+reason)
            need(not any(scratch.iterdir()),"PIPE_FAILURE_RESIDUE")

        client,future=start([True])
        try:
            for job in jobs:
                held=client.call("hold",job)
                need(held["status"]=="held","CLIENT_HOLD")
                detail=dict(field=job["field"],visit=job["visit"],exchange=held["exchange"])
                for role,item in held["files"].items():
                    candidate=Path(item["path"])
                    need(candidate.parent==scratch,"CLIENT_HELD_PATH")
                    with open_record(candidate) as reader:
                        need(file_digest(reader,"sha256").hexdigest()==item["fitsSha256"]==job["pins"][role],
                             "CLIENT_FILE_PIN")
                need(client.call("validate",detail)==dict(status="valid",exchange=held["exchange"]),"CLIENT_VALIDATE")
                need(client.call("release",detail)==dict(status="released",exchange=held["exchange"]),"CLIENT_RELEASE")
                need(not any(scratch.iterdir()),"CLIENT_RELEASE_RESIDUE")
            need(client.call("finish",{})==future.result(timeout=12)==dict(status="finished",visits=14),"CLIENT_FINISH")
        finally:
            client.stream.close()
        for kind, code in (("scope","ZTF_PHOTOMETRY_SUPERVISOR_SCOPE"),
                           ("pin","ZTF_PHOTOMETRY_SUPERVISOR_PIN"),
                           ("exchange","PHOTOMETRY_EXCHANGE_SCOPE"),
                           ("live","ZTF_PHOTOMETRY_SUPERVISOR_AUTHORITY")):
            live=[True]
            client,future=start(live)
            try:
                if kind=="scope":
                    client.send("hold",jobs[0],scope={**scope,"request":uuid4().hex})
                elif kind=="pin":
                    client.send("hold",jobs[0],bad_digest=True)
                else:
                    held=client.call("hold",jobs[0])
                    detail=dict(field=jobs[0]["field"],visit=jobs[0]["visit"],
                                exchange=uuid4().hex if kind=="exchange" else held["exchange"])
                    if kind=="live":
                        live[0]=False
                    try:
                        client.send("validate",detail)
                    except (BrokenPipeError,OSError) as error:
                        if kind!="live":
                            raise error
                expect_failure(future,code)
            finally:
                client.stream.close()
        client,future=start([True])
        need(client.call("hold",jobs[0])["status"]=="held","CLIENT_DISCONNECT_HOLD")
        client.stream.close()
        try:
            future.result(timeout=12)
        except (EOFError,BrokenPipeError):
            need(not any(scratch.iterdir()),"PIPE_DISCONNECT_RESIDUE")
        else:
            raise ValueError("PIPE_DISCONNECT_UNOBSERVED")
    return dict(visits=len(jobs),fits=2*len(jobs),rejections=4,disconnectCleanup=True,
                transportFramesObserved=True,canonicalAdmissionRequested=False,pixInsightStarted=False)


if __name__=="__main__":
    report=run(Path(sys.argv[1]),Path(sys.argv[2]))
    with Path(sys.argv[3]).open("xb") as stream:
        stream.write((json.dumps(report,indent=2,sort_keys=True)+"\n").encode())
    print(json.dumps(report))
