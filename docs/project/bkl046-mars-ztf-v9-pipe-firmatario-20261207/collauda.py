"""Exercise the local pipe with real Windows process identities."""
from contextlib import ExitStack
from hashlib import sha256
import csv
import ctypes as ct
from ctypes import wintypes as w
import json
import os
from pathlib import Path
import subprocess
import sys
from uuid import uuid4

HERE=Path(__file__).parent
sys.path.insert(0,str(HERE))
from conferma import OPERATION, PIPE_PREFIX, wire
from fonte_r4 import ProcessWitness,kernel
from pipe_firmatario import scoped_listener,PermitChannel,serve_permits


def facts(pid,handle):
    times=[w.FILETIME() for _ in range(4)]
    session=w.DWORD()
    assert kernel.GetProcessTimes(int(handle),*(ct.byref(it) for it in times))
    assert kernel.ProcessIdToSessionId(pid,ct.byref(session))
    return dict(pid=pid,creation=times[0].dwHighDateTime<<32|times[0].dwLowDateTime,session=session.value)


def requests(scope):
    return [dict(scope,action=action) for action in ("START_NATIVE","CLOSE_NATURAL")]


def client():
    data=json.loads(sys.stdin.buffer.readline())
    peer=ProcessWitness(**data["peer"])
    scope=data["scope"]
    live=dict(scope)
    packets=[]
    try:
        try:
            with PermitChannel(data["endpoint"],server=peer,scope=scope,read_live=lambda:dict(live)) as channel:
                for index,request in enumerate(requests(scope)):
                    if index==1 and data["mode"]=="clientR4Changed":
                        live["reservation"]=str(uuid4())
                    packets.append(channel.request(request).decode("ascii"))
        except (ValueError,OSError) as exc:
            print(json.dumps(dict(received=packets,reason=str(exc))))
        else:
            print(json.dumps(dict(received=packets,reason=None)))
    finally:
        peer.close()


def scenario(mode):
    utility=Path(os.environ["SystemRoot"])/"System32"/"whoami.exe"
    called=subprocess.run([str(utility),"/user","/fo","csv","/nh"],capture_output=True,check=True)
    sid=list(csv.reader(called.stdout.decode("ascii").splitlines()))[0][1]
    scope=dict(operation=OPERATION,reservation=str(uuid4()),session=2)
    endpoint=PIPE_PREFIX+uuid4().hex
    calls=[]
    with ExitStack() as stack:
        def spawn(*args):
            process=subprocess.Popen([sys.executable,"-I","-S","-B",*args],
                stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
            def stop():
                if process.stdin and not process.stdin.closed:
                    process.stdin.close()
                if process.poll() is None:
                    process.kill()
                    process.wait(timeout=5)
            stack.callback(stop)
            return process

        listener=stack.enter_context(scoped_listener(endpoint,client_sid=sid,service_sid=sid))
        listener.begin_accept()
        original=spawn(str(Path(__file__)), "client")
        standin=None
        if mode in {"foreignClient","foreignServer"}:
            standin=spawn("-c","import sys; sys.stdin.buffer.read()")
        actual=standin if mode=="foreignClient" else original
        witness=ProcessWitness(**facts(actual.pid,actual._handle))
        stack.callback(witness.close)
        kernel.GetCurrentProcess.restype=w.HANDLE
        peer=facts(standin.pid,standin._handle) if mode=="foreignServer" else facts(os.getpid(),kernel.GetCurrentProcess())
        original.stdin.write(wire(dict(peer=peer,scope=scope,endpoint=endpoint,mode=mode))+b"\n")
        original.stdin.flush()
        listener.accept(5)

        def emit(request):
            calls.append(request["action"])
            return b"fixture-"+sha256(wire(request)).hexdigest().encode("ascii")

        result=reason=None
        try:
            result=serve_permits(listener,client=witness,scope=scope,read_live=lambda:scope,emit=emit)
        except (ValueError,OSError) as exc:
            reason=str(exc)
        listener.close()
        original.stdin.close()
        original.stdin=None
        output,stderr=original.communicate(timeout=6)
        assert not stderr and original.returncode==0,(stderr,original.returncode)
        response=json.loads(output)
        if mode=="ordinary":
            assert reason is None and response["reason"] is None and result==2 and len(response["received"])==2 and len(calls)==2
        elif mode=="foreignClient":
            assert reason=="ZTF_SIGNER_PIPE_CLIENT" and not response["received"] and calls==[],(reason,response)
        elif mode=="foreignServer":
            assert response["reason"]=="ZTF_SIGNER_PIPE_SERVER" and calls==[],(reason,response)
        else:
            assert response["reason"]=="ZTF_SIGNER_PIPE_SERVER" and calls==["START_NATIVE"],(reason,response,calls)
        return dict(case=mode,emitterCalls=calls,replyCount=len(response["received"]),clientError=response["reason"])


if len(sys.argv)>1:
    client()
else:
    cases=[scenario(mode) for mode in ("ordinary","foreignClient","foreignServer","clientR4Changed")]
    print(json.dumps(dict(cases=cases,realLocalPipe=True,protectedDescriptorUsed=True,
        actualServiceTokenQualified=False,fixturePayloads=True,productionServiceStarted=False,
        pixInsightStarted=False,nativeAdmission=False)))
