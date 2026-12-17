
import base64, contextlib, hashlib, json, os, pathlib, runpy, subprocess, sys, uuid
src,node,coordinator,out=map(pathlib.Path,sys.argv[1:])
def pin(data):
    return hashlib.sha256(data).hexdigest()
assert pin(coordinator.read_bytes())=="d09aab4e9e1d20841503dbd6f4a520b7a2d4b738eeb06adecd339f7cf59b2335"
obs=runpy.run_path(str(src/"observe.py"))
op="BKL046_SATURATION_CAL9560_DSG_SHARED_001"
guardian_code="import os,runpy,sys; from pathlib import Path; c=runpy.run_path(sys.argv[1]); sys.exit(c['serve_bound']('BKL-046',sys.argv[2],Path(sys.argv[3]),lambda:[],os.getppid))"
def recv(p):
    data=p.stdout.readline(4097)
    assert data and len(data)<=4096,data
    return json.loads(data)
def send(p,obj):
    p.stdin.write(json.dumps(obj).encode()+b"\n")
    p.stdin.flush()

results={}
for mode in ("bound","missing-original"):
    folder=out/mode
    folder.mkdir()
    state=folder/"state"
    request=str(uuid.uuid4())
    run=folder/request
    run.mkdir()
    trust=str(folder/"trust.json")
    subject="d37869debdd834221c8b70a2cf89731453b80b6214aac306dffa31301f7c0e1c"
    with contextlib.ExitStack() as stack:
        def spawn(argv,stderr=None):
            return stack.enter_context(subprocess.Popen(argv,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=stderr))
        guard=spawn([sys.executable,"-I","-S","-B","-c",guardian_code,str(coordinator),op,str(state)],stderr=subprocess.PIPE)
        ready=recv(guard)
        assert ready["status"]=="LEASE_READY"
        reservation=ready["reservation"]
        a,o,z=(state/name for name in ("active.json",reservation+"-original.json",reservation+"-released.json"))
        issuer=spawn([str(node),str(src/"issuer-harness.cjs"),sys.executable,str(src/"observe.py"),trust,subject])
        start=recv(issuer)
        assert start["status"]=="ISSUER_READY"
        expected=dict(requestId=request,reservation=reservation,subjectSha256=subject,admissionBindingSha256="b"*64,
                      root=str(folder),kit=str(folder))
        policy=dict(trustFile=trust,trustSha256=start["trustSha256"],ticketFile=str(run/"ticket.json"),
                    claimDirectory=str(run/"claims"),expected=expected)
        witness_policy=dict(policy,waitMs=8000 if mode=="bound" else 600,expectTimeout=mode!="bound")
        witness=spawn([str(node),str(src/"bridge-harness.cjs"),"witness",
                        base64.b64encode(json.dumps(witness_policy).encode()).decode()])
        tag=recv(witness)
        assert tag=={"status":"BRIDGE_WAITING","parentPid":witness.pid} and not o.exists()
        assert not (run/"ticket.ready").exists()
        time_value=str(obs["facts"](witness._handle)[0])
        if mode=="bound":
            send(guard,dict(command="BIND_ORIGINAL",pid=witness.pid,creationFiletime=time_value))
            bound=recv(guard)
            assert bound["status"]=="ORIGINAL_BOUND" and str(bound["creationFiletime"])==time_value
        binding=dict(expected,operation=op,pid=witness.pid,creationFiletime=time_value,operatorPid=os.getpid(),
            guardianPid=guard.pid,nativePeer=dict(pid=witness.pid,creationFiletime=time_value),activeSha256=pin(a.read_bytes()),
            originalSha256=pin(o.read_bytes()) if mode=="bound" else "0"*64)
        send(issuer,dict(policy=policy,context=dict(config=dict(binding=binding),root=str(folder),kit=str(folder)),
                         active=str(a),original=str(o),released=str(z)))
        issuer.stdin.close()
        result=recv(issuer)
        assert issuer.wait(timeout=10)==0
        terminal=recv(witness)
        assert witness.wait(timeout=10)==0
        if mode=="bound":
            assert result["status"]=="ISSUED" and terminal=={"status":"BRIDGE_CONSUMED","witnessPid":witness.pid}
            assert len(list((run/"claims").glob("*.claim")))==1 and (run/"ticket.ready").exists()
            send(guard,{"command":"RELEASE"})
            assert recv(guard)=={"status":"LEASE_RELEASED"}
            assert guard.wait(timeout=10)==0 and not a.exists() and z.exists()
        else:
            assert result=={"status":"REFUSED","code":"CAL9560_TICKET_HELD_BYTES"}
            assert terminal=={"status":"BRIDGE_TIMEOUT_NO_TICKET"} and not (run/"ticket.ready").exists()
            assert a.exists() and not o.exists() and not z.exists()
            guard.stdin.close()
            assert guard.wait(timeout=10)!=0
        results[mode]=dict(bridgeWaitedBeforeBinding=True,
                           ticketConsumed=mode=="bound",replicaReleased=mode=="bound")
print(json.dumps({"cases":results,"nativeRuntimeEmulatedWithNode":True,"realR4Replica":True,
                  "realWindowsFiletimeChecked":True,"ephemeralSigner":True,"pixInsightStarted":False},sort_keys=True))

