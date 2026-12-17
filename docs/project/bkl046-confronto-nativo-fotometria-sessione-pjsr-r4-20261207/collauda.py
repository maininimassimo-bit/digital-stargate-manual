"""Bridge the JavaScript PJSR API test witness to the real Windows framed pipe."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from multiprocessing import Pipe
from pathlib import Path
import subprocess as sp
import sys
from uuid import uuid4

sys.path.insert(0,str(Path(__file__).resolve().parent))
from risultati import serve_results
import sessione_r4


def need(ok,reason):
    if not ok:
        raise ValueError(reason)


def send(child,obj):
    child.stdin.write(json.dumps(obj,ensure_ascii=True,separators=(",",":"))+"\n")
    child.stdin.flush()


def trial(root,base,node,inputs,outcome):
    token=uuid4().hex+uuid4().hex
    work=base/(outcome+"-"+uuid4().hex)
    work.mkdir()
    with ThreadPoolExecutor(max_workers=1) as pool:
        root_attempt=Path(work)
        scratch=root_attempt/"fits"
        scratch.mkdir()
        state=root_attempt/"state"
        with sessione_r4.r4(base,state) as (guardian,reservation):
            return leased(root,base,node,inputs,outcome,token,scratch,pool,state,guardian,reservation)


def leased(root,base,node,inputs,outcome,token,scratch,pool,state,guardian,reservation):
    run_scope=dict(operation=sessione_r4.OP,reservation=reservation,request=uuid4().hex)
    app=base/"sessione.cjs"
    host,peer=Pipe()
    def serve():
        with host:
            def live(current):
                observed=authority.read()
                return current==run_scope and observed["reservation"]==reservation and observed["operation"]==run_scope["operation"]
            return serve_results(host,root,scratch,run_scope,token,live)
    with peer, sp.Popen([node,str(app),*inputs],text=True,encoding="utf-8",stdin=sp.PIPE,
                        stdout=sp.PIPE,stderr=sp.PIPE) as child:
        with sessione_r4.bind(guardian,reservation,state,child) as authority:
            return exchange_session(child,peer,pool,serve,guardian,state,reservation,scratch,run_scope,token,outcome)

def exchange_session(child,peer,pool,serve,guardian,state,reservation,scratch,run_scope,token,outcome):
    future=pool.submit(serve)
    send(child,dict(runScope=run_scope,nonce=uuid4().hex,tokenSha256=sha256(token.encode()).hexdigest(),
                    stagingRoot=str(scratch),outcome=outcome))
    done=None
    mutate=False
    altered=False
    current=None
    count=0
    changed_request_pin=None
    for line in child.stdout:
        message=json.loads(line)
        action=message["action"]
        if action=="send":
            raw=message["line"].encode("ascii")
            if mutate:
                current=json.loads(raw)
                need(current["schema"]=="BKL046_ZTF_PHOTOMETRY_REQUEST_V1","PROXY_HEADER")
                current["frame"]=bytearray()
                mutate=False
            elif current is not None:
                frame=current["frame"]
                size=current["byteLength"]
                frame.extend(raw)
                if len(frame)==size:
                    payload=json.loads(frame)
                    if payload["action"]=="result-chunk":
                        payload["detail"]["text"]="!"+payload["detail"]["text"][1:]
                        altered=True
                        changed_request_pin=current["sha256"]
                    updated=json.dumps(payload,ensure_ascii=True,separators=(",",":")).encode()
                    header={k:v for k,v in current.items() if k!="frame"}
                    header.update(byteLength=len(updated),sha256=sha256(updated).hexdigest())
                    peer.send_bytes(json.dumps(header,sort_keys=True,separators=(",",":")).encode())
                    for offset in range(0,len(updated),1024):
                        peer.send_bytes(updated[offset:offset+1024])
                    current=None
            else:
                peer.send_bytes(raw)
        elif action=="receive":
            need(peer.poll(12),"PROXY_TIMEOUT")
            try:
                raw=peer.recv_bytes(2052)
            except (EOFError,BrokenPipeError):
                send(child,dict(line='{"status":"error"}'))
            else:
                need(int(raw[:4],16)==len(raw)-4,"PROXY_REPLY_LENGTH")
                body=json.loads(raw[4:])
                if changed_request_pin is not None:
                    body["requestSha256"]=changed_request_pin
                    changed_request_pin=None
                send(child,dict(line=json.dumps(body,separators=(",",":"))))
                count+=1
        elif action=="alterNextResultChunk":
            mutate=True
        elif action in ("done","failed"):
            done=message
        elif action=="close":
            peer.close()
        else:
            raise ValueError("PROXY_COMMAND")
        if not altered and outcome=="altered" and action=="receive" and current is None and not mutate:
            mutate=True
    code=child.wait(timeout=12)
    need(done is not None,"NODE_WITNESS_RESULT:"+child.stderr.read())
    if outcome=="success":
        accepted=future.result(timeout=12)
        need(code==0 and done["action"]=="done" and count>=56 and len(accepted)==14 and
             done["numericEndpoints"]==1232 and done["openedCount"]==28,"SESSION_RESULT")
        return dict(visits=done["visits"],numericEndpoints=done["numericEndpoints"],frames=count,
                    maxDelta=done["maxDelta"],allWindowsClosed=True,**sessione_r4.finish(guardian,state,reservation,outcome))
    try:
        future.result(timeout=12)
    except ValueError as error:
        need(str(error)=="PHOTO_RESULT_HASH" and altered and code==9
            and done["action"]=="failed","SESSION_WRONG_REJECTION:"+str(error))
    else:
        raise ValueError("SESSION_TAMPER_ACCEPTED")
    need(not any(scratch.iterdir()),"SESSION_FAILURE_RESIDUE")
    return dict(rejected=True,noCustodyResidue=True,**sessione_r4.finish(guardian,state,reservation,outcome))


if __name__=="__main__":
    base=Path(__file__).resolve().parent
    root,node,report,*inputs=sys.argv[1:]
    result=dict(success=trial(Path(root),base,node,inputs,"success"),
                altered=trial(Path(root),base,node,inputs,"altered"),
                nativeRuntimeUsed=False,canonicalAdmissionRequested=False)
    with Path(report).open("xb") as stream:
        stream.write((json.dumps(result,indent=2,sort_keys=True)+"\n").encode())
    print(json.dumps(result))
