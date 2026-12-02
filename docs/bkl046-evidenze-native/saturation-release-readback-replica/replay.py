
import base64, ctypes, datetime, hashlib, io, json, os, pathlib, subprocess, sys, tempfile, time, uuid, zipfile
from ctypes import wintypes

source,node,js,old_archive,scratch=map(pathlib.Path,sys.argv[1:])
h=lambda data:hashlib.sha256(data).hexdigest()
raw=source.read_bytes()
assert h(raw)=="d09aab4e9e1d20841503dbd6f4a520b7a2d4b738eeb06adecd339f7cf59b2335"
op="BKL046_SATURATION_CAL9560_DSG_SHARED_001"
guardian_code="import os,runpy,sys; c=runpy.run_path(sys.argv[1]); sys.exit(c['serve_bound']('BKL-046',sys.argv[2],__import__('pathlib').Path(sys.argv[3]),lambda:[],os.getppid))"
def packet(child):
    line=child.stdout.readline(131073)
    assert line,line
    return json.loads(line)
def send(child,obj):
    child.stdin.write((json.dumps(obj)+"\n").encode())
    child.stdin.flush()
def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()
def times(child):
    fields=[wintypes.FILETIME() for _ in range(4)]
    fn=ctypes.WinDLL("kernel32",use_last_error=True).GetProcessTimes
    fn.argtypes=[wintypes.HANDLE,*([ctypes.POINTER(wintypes.FILETIME)]*4)]
    fn.restype=wintypes.BOOL
    assert fn(int(child._handle),*(ctypes.byref(x) for x in fields))
    return [(x.dwHighDateTime<<32)|x.dwLowDateTime for x in fields]
def iso(ft):
    return (datetime.datetime(1601,1,1,tzinfo=datetime.timezone.utc)+datetime.timedelta(microseconds=ft//10)).isoformat()

with zipfile.ZipFile(old_archive) as z:
    metrics=z.read("numerical/uscite.json")
fixture=json.loads(metrics)["fixtureSha256"]
results={}
for name in ("valid","altered","missing-readback","wrong-readback"):
    state=scratch/name
    state.mkdir()
    with subprocess.Popen([sys.executable,"-I","-S","-B","-c",guardian_code,str(source),op,str(state)],
                          stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE) as guard:
        ready=packet(guard)
        assert ready["status"]=="LEASE_READY"
        reservation=ready["reservation"]
        with subprocess.Popen([sys.executable,"-I","-S","-B","-c","import sys; sys.stdin.buffer.read()"],
                              stdin=subprocess.PIPE) as witness:
            pid=witness.pid
            creation=times(witness)[0]
            send(guard,dict(command="BIND_ORIGINAL",pid=pid,creationFiletime=str(creation)))
            bound=packet(guard)
            assert bound["status"]=="ORIGINAL_BOUND" and bound["pid"]==pid
            active=state/"active.json"
            original=state/(reservation+"-original.json")
            result=state/(reservation+"-released.json")
            active_raw,original_raw=active.read_bytes(),original.read_bytes()
            binding=dict(requestId=str(uuid.uuid4()),reservation=reservation,subjectSha256="d37869debdd834221c8b70a2cf89731453b80b6214aac306dffa31301f7c0e1c",
                         admissionBindingSha256="b"*64,inputManifestSha256=fixture,pid=pid,creationFiletime=str(creation))
            storage=json.dumps(binding,separators=(",",":")).encode()
            seal=json.dumps(dict(schema="BKL046_SATURATION_NUMERICAL_SEAL_V1",bindingSha256=h(storage),manifestSha256=h(metrics),
                                 cases=32,checks=160,apertureRefusals=2)).encode()
            with io.BytesIO() as data:
                with zipfile.ZipFile(data,"w",zipfile.ZIP_STORED) as z:
                    for member,b in (("binding.json",storage),("numerical-seal.json",seal),("numerical/uscite.json",metrics)):
                        z.writestr(zipfile.ZipInfo(member,(1980,1,1,0,0,0)),b)
                archive=data.getvalue()
            sealed=now()
            closed=now()
            time.sleep(0.06)
            witness.stdin.close()
            assert witness.wait(timeout=10)==0
            exited=iso(times(witness)[1])
            time.sleep(0.06)
            assert iso(creation) <= sealed <= closed <= exited <= now(), (iso(creation),sealed,closed,exited,now())
            context={**binding,"operation":op,"pixInsightSha256":"e"*64,
                     "startedUtc":iso(creation),"process":{"pid":pid,"creationFiletime":str(creation),"sessionId":1,"windowId":"0x4455"},
                     "storageBindingSha256":h(storage),"sealSha256":h(seal),"inventorySha256":h(metrics),
                     "activeSha256":h(active_raw),"originalSha256":h(original_raw)}
            job={"case":name,"context":context,"sealedUtc":sealed,"closedUtc":closed,"exitedUtc":exited,"observedUtc":now(),
                 "activePath":str(active),"originalPath":str(original),"releasedPath":str(result),
                 "archive":base64.b64encode(archive).decode(),"seal":base64.b64encode(seal).decode()}
            with subprocess.Popen([str(node),str(js)],stdin=subprocess.PIPE,stdout=subprocess.PIPE) as consumer:
                send(consumer,job)
                message=packet(consumer)
                if name!="altered":
                    assert message=={"command":"RELEASE"}
                    assert active.read_bytes()==active_raw and original.read_bytes()==original_raw and not result.exists()
                    send(guard,message)
                    ack=packet(guard)
                    assert ack=={"status":"LEASE_RELEASED"}
                    send(consumer,ack)
                    response=packet(consumer)
                    if name=="valid":
                        assert response["status"]=="LEASE_RELEASED"
                        assert response["commonReceiptSha256"]==h(result.read_bytes())
                    else:
                        assert response=={"retained":False,"readbackRejected":True}
                    assert guard.wait(timeout=10)==0 and not active.exists()
                    assert json.loads(result.read_bytes())["parentExitCode"]==0
                else:
                    assert message=={"retained":True,"readbackRejected":False}
                    assert guard.poll() is None and active.read_bytes()==active_raw and not result.exists()
                    guard.stdin.close()
                    assert guard.wait(timeout=10)!=0
                    assert active.read_bytes()==active_raw and not result.exists()
                consumer.stdin.close()
                assert consumer.wait(timeout=10)==0
            results[name]={"releaseMessagesForwarded":int(name!="altered"),"readbackConfirmed":name=="valid","activeAfterTest":active.exists(),
                           "receiptAfterTest":result.exists(),"witnessExit":0}
print(json.dumps({"cases":results,"coordinatorSha256":h(raw),"canonicalRegistryAccessed":False,
                  "nativeRun":False,"windowAndSignerFixture":True,"metricsReusedFromReplica":True},sort_keys=True))


