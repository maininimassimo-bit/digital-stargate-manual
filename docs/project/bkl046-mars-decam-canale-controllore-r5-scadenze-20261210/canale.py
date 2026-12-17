"""Bind two reviewed SCM actions to one authenticated local pipe session."""
from base64 import b64decode,b64encode
from hashlib import sha256
from contextlib import contextmanager
import ctypes as ct
import json
import os
from pathlib import Path
import re
from time import monotonic


HERE=Path(__file__).resolve().parent
BASE=HERE.parent
PIPE=BASE/"BKL046-MARS-DECam-Canale-Osservatore-V3-20261210/broker_pipe.py"
PIPE_PIN="803dcd327dbd1f4835484e1107d55ab5ef7b2ef1dc554e624b41009af27c2b9c"
IDENTITY=Path("O:/BKL046-MARS-roundtrip-padre-figlio-v1/identita.py")
IDENTITY_PIN="3ec43f484c239bdf6d002d1b455fb033baee84c1ba13a2bf324aa92703c15eca"
PREFIX=r"\\.\pipe\DSG-MARS-DECAM-Dispatch-R5"
LIMIT=180224
NONCE=re.compile("[a-f0-9]{32}")
PIN=re.compile("[a-f0-9]{64}")
LIMITS=(210,95,60,5)


def need(ok,label):
    if not ok:
        raise ValueError(label)


class Budget:
    def __init__(self,fixture,limits):
        need(limits is None or fixture,"DECAM_ADMIN_CHANNEL_BUDGET")
        self.overall,self.idle,self.response,self.ack=LIMITS if limits is None else limits
        need(all(type(value) in (float,int) and 0<value<=maximum
                 for value,maximum in zip((self.overall,self.idle,self.response,self.ack),LIMITS,strict=True)),
             "DECAM_ADMIN_CHANNEL_BUDGET")
        self.cutoff=monotonic()+self.overall

    def until(self,seconds):
        return min(self.cutoff,monotonic()+seconds)


def still_connected(pipe,handle,side,pid):
    pipe["assert_peer"](handle,side,pid)
    peek=pipe["kernel"].PeekNamedPipe
    peek.argtypes=[ct.c_void_p,ct.c_void_p,ct.c_ulong,ct.c_void_p,ct.c_void_p,ct.c_void_p]
    peek.restype=ct.c_int
    if not peek(handle,None,0,None,None,None):
        raise ct.WinError(ct.get_last_error())


def sha(raw):
    return sha256(raw).hexdigest()


def load(path,pin):
    raw=path.read_bytes()
    need(sha(raw)==pin,"DECAM_ADMIN_CHANNEL_CODE_PIN")
    module={"__name__":"pinned_admin_pipe","__file__":str(path)}
    exec(compile(raw,str(path),"exec"),module)
    return module


def io():
    pipe=load(PIPE,PIPE_PIN)
    pipe.update(address=PREFIX,limit=LIMIT)
    return pipe


def identity(pid):
    process=load(IDENTITY,IDENTITY_PIN)
    with process["LiveProcess"](pid) as live:
        facts=live.observe()
        return {**facts,"imageSha256":process["image_digest"](Path(facts["exe"]))}


def encode(row):
    return json.dumps(row,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")


def packet(raw,fields):
    need(type(raw) is bytes and 0<len(raw)<=LIMIT,"DECAM_ADMIN_CHANNEL_LENGTH")
    row=json.loads(raw)
    need(type(row) is dict and set(row)==fields and encode(row)==raw,"DECAM_ADMIN_CHANNEL_FRAME")
    return row


def decode(raw,limit):
    need(type(raw) is str and len(raw)<=((limit+2)//3)*4,"DECAM_ADMIN_CHANNEL_BLOB")
    out=b64decode(raw,validate=True)
    need(0<len(out)<=limit and b64encode(out).decode()==raw,"DECAM_ADMIN_CHANNEL_BLOB")
    return out


def role_dispatch(subject_pin,policy_pin,deploy,operate):
    need(PIN.fullmatch(subject_pin) and PIN.fullmatch(policy_pin),"DECAM_ADMIN_CHANNEL_CONFIG")
    phase=0
    handed=None
    issued=None

    def request(raw):
        nonlocal phase,handed,issued
        if phase==0:
            row=packet(raw,{"action","request","policySha256"})
            need(row["action"]=="ISSUE_DEPLOYMENT" and row["policySha256"]==policy_pin,
                 "DECAM_ADMIN_CHANNEL_ORDER")
            envelope=decode(row["request"],126976)
            command=json.loads(envelope)
            need(command.get("schema")=="BKL046_DECAM_DEPLOYMENT_REQUEST_R5_V1" and
                 command.get("chain",{}).get("subjectSha256")==subject_pin,"DECAM_ADMIN_CHANNEL_SUBJECT")
            exact=decode(command["handoff"],32768)
            need(sha(exact)==command["handoffSha256"],"DECAM_ADMIN_CHANNEL_HANDOFF")
            phase=-1
            receipt,response=deploy(envelope,policy_pin)
            note=json.loads(response)
            need(receipt["requestSha256"]==sha(envelope) and receipt["responseSha256"]==sha(response) and
                 receipt["policySha256"]==policy_pin and receipt["serviceStopped"] is True and
                 receipt["exitCode"]==0 and note["handoffSha256"]==sha(exact),"DECAM_ADMIN_CHANNEL_SERVICE_RESPONSE")
            job=decode(note["job"],98304)
            need(sha(job)==note["jobFileSha256"],"DECAM_ADMIN_CHANNEL_JOB")
            handed,issued=exact,job
            phase=1
            return encode({"action":"ISSUE_DEPLOYMENT_RESULT","receipt":receipt,"response":b64encode(response).decode()})
        need(phase==1,"DECAM_ADMIN_CHANNEL_ORDER")
        row=packet(raw,{"action","jobSha256","handoffSha256"})
        phase=-1
        need(row["action"]=="START_OPERATOR" and row["jobSha256"]==sha(issued) and
             row["handoffSha256"]==sha(handed),"DECAM_ADMIN_CHANNEL_OPERATOR_SCOPE")
        receipt=operate(issued,handed)
        need(receipt["jobSha256"]==row["jobSha256"] and receipt["handoffSha256"]==row["handoffSha256"]
             and receipt["serviceStarted"] is True and type(receipt["pid"]) is int and receipt["pid"]>0,
             "DECAM_ADMIN_CHANNEL_OPERATOR_RECEIPT")
        phase=2
        return encode({"action":"START_OPERATOR_RESULT","receipt":receipt})

    return request


def matched(handle, expected, image_digest):
    seen=handle.observe()
    need(seen=={key:value for key,value in expected.items() if key!="imageSha256"} and
         image_digest(Path(seen["exe"]))==expected["imageSha256"],"DECAM_ADMIN_CHANNEL_PEER")
    return seen


def check_context(nonce,client,server):
    fields={"pid","creationFiletime","session","exe","imageSha256"}
    need(type(nonce) is str and NONCE.fullmatch(nonce) and
         all(type(row) is dict and set(row)==fields and type(row["pid"]) is int and row["pid"]>0 and
             type(row["session"]) is int and row["session"]>0 and PIN.fullmatch(row["imageSha256"]) and
             type(row["creationFiletime"]) is str and row["creationFiletime"].isdigit() and
             Path(row["exe"]).is_absolute() for row in (client,server)) and client["pid"]!=server["pid"] and
         client["session"]==server["session"],"DECAM_ADMIN_CHANNEL_CONTEXT")


@contextmanager
def endpoint(pipe,name,user_sid,fixture):
    pipe["check_name"](name,fixture)
    need(re.fullmatch(r"S-1-5-21-(?:[0-9]+-){3}[0-9]+",user_sid),"DECAM_ADMIN_CHANNEL_SID")
    sddl=f"D:P(A;;GA;;;SY)(A;;GA;;;BA)(A;;0x100083;;;{user_sid})S:(ML;;NW;;;ME)"
    security,kernel=pipe["security"],pipe["kernel"]
    descriptor=ct.c_void_p()
    if not security.ConvertStringSecurityDescriptorToSecurityDescriptorW(sddl,1,ct.byref(descriptor),None):
        raise ct.WinError(ct.get_last_error())
    try:
        cls=pipe["SecurityAttributes"]
        attrs=cls(ct.sizeof(cls),descriptor,False)
        handle=kernel.CreateNamedPipeW(name,0x40080003,0x0E,1,LIMIT+1,LIMIT+1,1000,ct.byref(attrs))
        if handle==pipe["INVALID_HANDLE"]:
            raise ct.WinError(ct.get_last_error())
    finally:
        kernel.LocalFree(descriptor)
    try:
        yield handle
    finally:
        pipe["win"].CloseHandle(handle)

def serve(*,nonce,client,server,user_sid,handle_action,ready,fixture=False,limits=None):
    check_context(nonce,client,server)
    need(os.getpid()==server["pid"],"DECAM_ADMIN_CHANNEL_LOCAL")
    pipe=io()
    facts=load(IDENTITY,IDENTITY_PIN)
    name=PREFIX+("-fixture-" if fixture else "-")+nonce
    with facts["LiveProcess"](client["pid"]) as remote, facts["LiveProcess"](server["pid"]) as local:
        matched(remote,client,facts["image_digest"])
        matched(local,server,facts["image_digest"])
        # The client is authenticated by Win32 PID plus pinned process identity. Limit data access to the configured endpoint SID.
        with endpoint(pipe,name,user_sid,fixture) as handle:
            ready()
            connection=pipe["win"].ConnectNamedPipe(handle,overlapped=True)
            _,error=pipe["complete"](connection,12000)
            need(error in (0,535),"DECAM_ADMIN_CHANNEL_CONNECT")
            budget=Budget(fixture,limits)
            for _ in range(2):
                pipe["assert_peer"](handle,True,client["pid"])
                matched(remote,client,facts["image_digest"])
                request=pipe["read"](handle,budget.until(budget.idle))
                deadline=budget.until(budget.response)

                def guard():
                    pipe["seconds_left"](deadline)
                    still_connected(pipe,handle,True,client["pid"])
                    matched(remote,client,facts["image_digest"])
                    matched(local,server,facts["image_digest"])

                guard()
                response=handle_action(request,guard)
                guard()
                pipe["write"](handle,response,deadline)
                need(pipe["read"](handle,budget.until(budget.ack))==sha(response).encode("ascii"),
                     "DECAM_ADMIN_CHANNEL_ACK")
                pipe["assert_peer"](handle,True,client["pid"])


def exchange(*,nonce,client,server,steps,fixture=False,limits=None):
    check_context(nonce,client,server)
    need(os.getpid()==client["pid"],"DECAM_ADMIN_CHANNEL_LOCAL")
    pipe=io()
    facts=load(IDENTITY,IDENTITY_PIN)
    name=PREFIX+("-fixture-" if fixture else "-")+nonce
    with facts["LiveProcess"](server["pid"]) as remote:
        matched(remote,server,facts["image_digest"])
        handle=pipe["kernel"].CreateFileW(name,0x100083,0,None,3,0x40110000,None)
        if handle==pipe["INVALID_HANDLE"]:
            raise OSError("DECAM_ADMIN_CHANNEL_OPEN")
        results=[]
        try:
            budget=Budget(fixture,limits)
            for make,check in steps:
                idle=budget.until(budget.idle)
                pipe["assert_peer"](handle,False,server["pid"])
                matched(remote,server,facts["image_digest"])
                request=make()
                pipe["write"](handle,request,idle)
                deadline=budget.until(budget.response)
                response=pipe["read"](handle,deadline)
                pipe["assert_peer"](handle,False,server["pid"])
                matched(remote,server,facts["image_digest"])
                ack=budget.until(budget.ack)
                results.append(check(response))
                pipe["write"](handle,sha(response).encode("ascii"),ack)
        finally:
            pipe["win"].CloseHandle(handle)
    return results
