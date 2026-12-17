"""Use Windows original/peer/helper ancestry to qualify nested Drizzle authority."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from types import ModuleType
from time import time_ns
from base64 import b64decode, b64encode

ROOT=Path(__file__).resolve().parent
R4=Path(r"K:\DigitalStarGate\pixinsight-coordination-20261114-r1")


def require(ok,label):
    if not ok:
        raise ValueError(label)


def sha(data):
    return sha256(data).hexdigest()


def load(path,pin,name):
    source=path.read_bytes()
    require(sha(source)==pin,"pinned side of the fixture")
    module=ModuleType(name)
    module.__file__=str(path)
    sys.modules[name]=module
    exec(compile(source,str(path),"exec"),module.__dict__)
    return module


def observe(base,name,g,spec,observers):
    state=base/name
    staging=base/(name+"-handoff")
    staging.mkdir()
    sink=staging/"output"
    state.mkdir()
    sink.mkdir()
    lease=original=None
    try:
        lease=g.start([ROOT/"guardian.py","--guardian",R4,state])
        events=g.ready(lease.stdout)
        reserved=g.receive(events,"LEASE_READY")["reservation"]
        original=subprocess.Popen(["node",str(ROOT/"chain.cjs")],stdin=subprocess.PIPE,
                                  stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,
                                  creationflags=subprocess.CREATE_NO_WINDOW)
        observations=g.ready(original.stdout)
        ready=g.receive(observations,"NESTED_HELPER_READY")
        peer,helper=ready["peerPid"],ready["helperPid"]
        birth=g.born(original)
        g.send(lease,dict(command="BIND_ORIGINAL",pid=original.pid,creationFiletime=birth))
        ack=g.receive(events,"ORIGINAL_BOUND")
        require(ack["pid"]==original.pid and ack["creationFiletime"]==birth,"exact original")
        with observers.open(peer) as ph, observers.open(helper) as hh:
            facts=observers.sample({peer:ph,helper:hh})
        require(facts[peer]["parentPid"]==original.pid and facts[helper]["parentPid"]==peer and
                int(birth)<=facts[peer]["creationFiletime"]<=facts[helper]["creationFiletime"],
                "real nested ancestry")
        active=(state/"active.json").read_bytes()
        identity=(state/(reserved+"-original.json")).read_bytes()
        context=dict(reservation=reserved,pid=original.pid,creationFiletime=birth,
                      descriptorSha256=sha(b"isolated Drizzle authority descriptor"),
                      bindingSha256=sha(b"isolated fixture input binding"))
        b=dict(context,operatorPid=ack["callerPid"],guardianPid=lease.pid,peerPid=peer,
               helperPid=helper,peerCreationFiletime=str(facts[peer]["creationFiletime"]),
               helperCreationFiletime=str(facts[helper]["creationFiletime"]),
               activeSha256=sha(active),originalSha256=sha(identity))
        config=dict(exe=sys.executable,server=str(ROOT/"authority.py"),coordinator=str(R4/"coordinator.py"),
                    helpers=spec["helpers"],witness=str(ROOT/"chain.cjs"),state=str(state),binding=b)
        now=time_ns()//1_000_000
        payload=dict(schema="BKL046_DRIZZLE_LAYOUT_HELPER_HANDOFF_V1",scope="ISOLATED_LAYOUT_ONLY",
                     context=config,binding=context,output=str(sink),notBeforeMs=now-100,expiresMs=now+15000)
        doc=staging/"handoff.json"
        raw=(json.dumps(payload,sort_keys=True)+chr(10)).encode()
        with doc.open("xb") as stream:
            stream.write(raw)
        expected=sha(raw)
        claim=staging/"handoff.claim.json"
        data=bytes.fromhex("0000803f000000800000003e")
        proof=dict(file=str(doc),sha256=expected)
        steps=[dict(seq=0,action="bootstrap",proof=proof,directory=str(staging)),
               dict(seq=1,action="open",args=context),
               dict(seq=2,action="put",args=dict(leaf="layout.f32le",sha256=sha(data),
                    base64=b64encode(data).decode())),
               dict(seq=3,action="read",args={"leaf":"layout.f32le"})]
        if name=="no-bootstrap":
            steps=steps[1:]
        if name=="out-of-scope":
            steps[2]["args"]["leaf"]="centered-a-float64.integration.f32le"
            steps=steps[:3]
        if name=="premature-eof":
            steps=steps[:2]
        body = b"".join((json.dumps(step)+chr(10)).encode("ascii") for step in steps)
        original.stdin.buffer.write(body)
        original.stdin.buffer.flush()
        original.stdin.close()
        responses=[]
        while True:
            line=observations.get(timeout=15)
            if line is None:
                break
            responses.append(json.loads(line))
        if name=="valid":
            require([r.get("seq") for r in responses]==[0,1,2,3] and all(r["ok"] for r in responses) and
                    responses[0]["handoffSha256"]==expected and
                    responses[0]["authorityGeneration"]==responses[1]["authorityGeneration"],
                    "bootstrap receipt and same channel authority: "+str(responses))
            layout=sink/"layout.f32le"
            require(layout.read_bytes()==data==b64decode(responses[-1]["base64"]) and
                    sha(data)==responses[-1]["sha256"] and original.wait(timeout=15)==0,
                    "exact layout readback")
            seal=json.loads(claim.read_bytes())
            require(seal["handoffSha256"]==expected and seal["helperPid"]==helper
                    and seal["reservation"]==reserved,"exact one-shot claim")
        else:
            bad=responses[-1]
            reason={"no-bootstrap":"bootstrap must precede","out-of-scope":"layout-only operation",
                    "premature-eof":"incomplete layout-only"}[name]
            require(bad["status"]=="NESTED_AUTHORITY_REFUSED" and reason in bad["reason"]
                    and not any(sink.iterdir()) and original.wait(timeout=15)==37,
                    "sequence denied before any output file")
            require(claim.exists()==(name!="no-bootstrap"),"claim history preserved")
        g.send(lease,dict(command="RELEASE"))
        released=state/(reserved+"-released.json")
        if name=="valid":
            g.receive(events,"LEASE_RELEASED")
            require(lease.wait(timeout=15)==0 and released.is_file() and not (state/"active.json").exists(),
                    "same lease released")
        else:
            denied=g.receive(events,"ISOLATED_REFUSAL")
            require(denied["reason"]=="PARENT_FAILED_RESERVATION_RETAINED" and
                    (state/"active.json").read_bytes()==active and not released.exists() and
                    lease.wait(timeout=15)==3,"failed lease retained")
        return dict(realAncestryChecked=True,files=len(list(sink.iterdir())),released=name=="valid",
                    retained=name!="valid")
    finally:
        for item in (original,lease):
            g.cleanup(item)


def main():
    output=Path(sys.argv[1]).resolve()
    require(output.parent==ROOT and output.name in ("prova","replay"),"isolated destination")
    raw=(ROOT/"protocollo.json").read_bytes()
    spec=json.loads(raw)
    require(sha((ROOT/"authority.py").read_bytes())==spec["authorityPin"]
            and sha((ROOT/"chain.cjs").read_bytes())==spec["chainPin"],"nested endpoint pins")
    guardian=load(ROOT/"guardian.py",spec["guardianHarnessPin"],"guardian_harness")
    runtime=load(R4/"coordinator.py",spec["coordinatorPin"],"pinned_r4")
    helper=Path(spec["helpers"])
    load(helper/"binding.py",spec["bindingSourcePin"],"binding")
    observer=load(helper/"collect_binding.py",spec["collectorSourcePin"],"collector")
    facts=observer.ProcessObservers(runtime.toolhelp)
    rows={name:observe(output,name,guardian,spec,facts) for name in spec["scenarios"]}
    report=dict(schema="BKL046_DRIZZLE_LAYOUT_ENDPOINT_PIPE_ISOLATED_V1",
                protocolSha256=sha(raw),scenarios=rows,actualWindowsProcesses=True,syntheticPeer=True,
                nativeExecutions=0,scientificClosures=0,admissionRequested=False,canonicalRegistryAccessed=False)
    with (output/"riepilogo.json").open("x",encoding="utf-8",newline="\n") as file:
        file.write(json.dumps(report,sort_keys=True,indent=2)+"\n")
    print(json.dumps(report,sort_keys=True))


if __name__=="__main__":
    main()
