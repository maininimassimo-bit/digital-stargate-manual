"""Load and serve the claim broker under the identity verified by the service host."""
from base64 import b64encode
from hashlib import file_digest,sha256
import ctypes as ct
from ctypes import wintypes as w
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import types

CONTROL=Path("C:/Program Files/DSG-MARS-PJSR-1719-Control")
HERE=Path(__file__).parent
PIPE_PIN="a2474e4ced630946526a1c76e7edcd53aefc70c61999337606ffd721c4ace18a"
IDENTITY_PIN="eaab417a9b3a6d2bd3164d6d7e3236c9ca25deeb197ed5cba0c7fa265b77d49f"
WORKER_PIN="693aa74a6032ea2389b58be96128f6b8ef60552982dc20e62db2f909074b8cd9"
kernel=ct.WinDLL("kernel32",use_last_error=True)
security=ct.WinDLL("advapi32",use_last_error=True)
for dll,name,args,result in (
    (kernel,"OpenProcess",[w.DWORD,w.BOOL,w.DWORD],w.HANDLE),
    (kernel,"CloseHandle",[w.HANDLE],w.BOOL),
    (kernel,"WaitForSingleObject",[w.HANDLE,w.DWORD],w.DWORD),
    (kernel,"ProcessIdToSessionId",[w.DWORD,ct.POINTER(w.DWORD)],w.BOOL),
    (kernel,"DisconnectNamedPipe",[w.HANDLE],w.BOOL),
    (kernel,"LocalFree",[ct.c_void_p],ct.c_void_p),
    (security,"OpenProcessToken",[w.HANDLE,w.DWORD,ct.POINTER(w.HANDLE)],w.BOOL),
    (security,"GetTokenInformation",[w.HANDLE,w.DWORD,ct.c_void_p,w.DWORD,ct.POINTER(w.DWORD)],w.BOOL),
    (security,"ConvertSidToStringSidW",[ct.c_void_p,ct.POINTER(ct.c_void_p)],w.BOOL),
):
    call=getattr(dll,name)
    call.argtypes=args
    call.restype=result


def need(ok,error):
    if not ok:
        raise ValueError(error)


def pinned(path,wanted,cap=65536):
    before=path.lstat()
    need(stat.S_ISREG(before.st_mode) and before.st_nlink==1 and 0<before.st_size<=cap and
         path.resolve(strict=True)==path and not before.st_file_attributes&stat.FILE_ATTRIBUTE_REPARSE_POINT,
         "PJSR_WORKLOAD_SOURCE_TYPE")
    raw=path.read_bytes()
    after=path.lstat()
    need(sha256(raw).hexdigest()==wanted and (after.st_ino,after.st_mtime_ns,after.st_size)==
         (before.st_ino,before.st_mtime_ns,before.st_size),"PJSR_WORKLOAD_SOURCE_PIN")
    return raw


def load(path,pin):
    m=types.ModuleType("pjsr_service_component")
    m.__file__=str(path)
    exec(compile(pinned(path,pin),str(path),"exec"),m.__dict__)
    return m


def client_identity(pid,sid_type):
    handle=kernel.OpenProcess(0x101000,False,pid)
    if not handle:
        raise ct.WinError(ct.get_last_error())
    token=w.HANDLE()
    try:
        if not security.OpenProcessToken(handle,8,ct.byref(token)):
            raise ct.WinError(ct.get_last_error())
        length=w.DWORD()
        security.GetTokenInformation(token,1,None,0,ct.byref(length))
        need(0<length.value<=65536,"PJSR_WORKLOAD_CLIENT_TOKEN_SIZE")
        data=ct.create_string_buffer(length.value)
        if not security.GetTokenInformation(token,1,data,length,ct.byref(length)):
            raise ct.WinError(ct.get_last_error())
        item=sid_type.from_buffer(data)
        string=ct.c_void_p()
        if not security.ConvertSidToStringSidW(item.sid,ct.byref(string)):
            raise ct.WinError(ct.get_last_error())
        try:
            sid=ct.wstring_at(string)
        finally:
            kernel.LocalFree(string)
        observed=w.DWORD()
        if not kernel.ProcessIdToSessionId(pid,ct.byref(observed)):
            raise ct.WinError(ct.get_last_error())
        need(kernel.WaitForSingleObject(handle,0)==258,"PJSR_WORKLOAD_CLIENT_EXITED")
        return {"pid":pid,"session":observed.value,"sid":sid}
    finally:
        if token:
            kernel.CloseHandle(token)
        kernel.CloseHandle(handle)


def peer_allowed(row,sid):
    return row["sid"]==sid and row["session"]>0 and row["pid"]>0


def prepare(control,service_sid,policy_pin):
    need(HERE.resolve()==CONTROL/"service" and control==CONTROL,"PJSR_WORKLOAD_SCOPE")
    raw=pinned(control/"worker-config.json",policy_pin,8192)
    policy=json.loads(raw)
    need(policy["schema"]=="BKL046_MARS_PJSR_WORKER_POLICY_V1" and policy["serviceSid"]==service_sid and
         Path(policy["python"])==Path(sys.executable) and
         re.fullmatch(r"S-1-5-21-(\d+-){3}\d+",policy["operatorSid"]),"PJSR_WORKLOAD_POLICY")
    node=Path(policy["node"])
    need(node.is_absolute() and node.resolve(strict=True)==node and node.parent.is_relative_to(control/"runtime"),
         "PJSR_WORKLOAD_NODE_PATH")
    with node.open("rb") as file:
        need(file_digest(file,"sha256").hexdigest()==policy["nodeSha256"],"PJSR_WORKLOAD_NODE_PIN")
    identity=load(control/"BKL046-MARS-PJSR-chiave-servizio-v370/custodia_dpapi.py",IDENTITY_PIN)
    transport=load(control/"BKL046-MARS-PJSR-broker-ipc-v369/broker_pipe.py",PIPE_PIN)
    signer=HERE/"broker_worker.cjs"
    signer_raw=pinned(signer,WORKER_PIN)
    wrapper=("const M=require('node:module');const p=process.argv[1];const m=new M(p,module);"
             "m.filename=p;m._compile(Buffer.from(process.argv[2],'base64').toString('utf8'),p);"
             "m.exports.main(Number(process.argv[3]),process.argv[4]);")
    env={k:v for k,v in os.environ.items() if k.upper() not in {"NODE_OPTIONS","NODE_PATH","PYTHONPATH","PYTHONHOME"}}
    def invoke(request,pid):
        args=[str(node),"-e",wrapper,str(signer),b64encode(signer_raw).decode("ascii"),str(pid),policy_pin]
        result=subprocess.run(args,input=request,capture_output=True,timeout=6,env=env,cwd=control,
                              creationflags=subprocess.CREATE_NO_WINDOW)
        need(result.returncode==0 and 0<len(result.stdout)<=4096,"PJSR_WORKLOAD_SIGNER_REFUSED")
        return result.stdout

    def serve_until_stop(stop):
        caller=policy["operatorSid"]
        def expected(pid):
            return not stop.is_set() and peer_allowed(client_identity(pid,identity.SidAndAttributes),caller)
        def sign_request(request,pid):
            need(expected(pid),"PJSR_WORKLOAD_CLIENT_CHANGED")
            return invoke(request,pid)
        with transport.serve(transport.address,service_sid=service_sid,operator_sid=caller) as handle:
            while not stop.is_set():
                try:
                    transport.transact_server(handle,expected_client=expected,respond=sign_request)
                except (TimeoutError,ValueError,subprocess.TimeoutExpired):
                    # An unconfirmed claim is never retried. Accept only the next independent request.
                    pass
                except OSError as exc:
                    if exc.winerror not in {5,6,109,232,233,995}:
                        raise
                finally:
                    if not kernel.DisconnectNamedPipe(handle) and ct.get_last_error() not in {232,233}:
                        raise ct.WinError(ct.get_last_error())
    return serve_until_stop
