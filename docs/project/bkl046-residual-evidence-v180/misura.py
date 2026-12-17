"""Exercise the Drizzle transport against live R4 custody, using scratch state only."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parent
BASE=Path(r"K:\DigitalStarGate\pixinsight-coordination-20261114-r1")


def require(ok,label):
    if not ok:
        raise ValueError(label)


def sha(data):
    return sha256(data).hexdigest()


def run(base,name,guard,spec):
    state=base/name
    sink=base/(name+"-output")
    state.mkdir()
    sink.mkdir()
    guardian=client=None
    try:
        guardian=guard["start"]([ROOT/"guardian.py","--guardian",BASE,state])
        recv=guard["ready"](guardian.stdout)
        lease=guard["receive"](recv,"LEASE_READY")["reservation"]
        client=subprocess.Popen(["node",str(ROOT/"original.cjs")],stdin=subprocess.PIPE,
                                stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,
                                creationflags=subprocess.CREATE_NO_WINDOW)
        frames=guard["ready"](client.stdout)
        birth=guard["born"](client)
        guard["send"](guardian,dict(command="BIND_ORIGINAL",pid=client.pid,creationFiletime=birth))
        ack=guard["receive"](recv,"ORIGINAL_BOUND")
        require(ack["pid"]==client.pid and ack["creationFiletime"]==birth,"isolated real original")
        active=state/"active.json"
        active_raw=active.read_bytes()
        original=state/(lease+"-original.json")
        descriptor=sha(b"isolated Drizzle output mock")
        kit=sha(b"isolated kit reference")
        context=dict(reservation=lease,pid=client.pid,creationFiletime=birth,
                     descriptorSha256=descriptor,bindingSha256=kit)
        expected=dict(context,operatorPid=ack["callerPid"],guardianPid=guardian.pid,
                      activeSha256=sha(active_raw),originalSha256=sha(original.read_bytes()))
        if name=="wrong-creation":
            expected["creationFiletime"]=str(int(birth)+1)
        channel=dict(exe=sys.executable,server=str(ROOT/"authority.py"),coordinator=str(BASE/"coordinator.py"),
                     helpers=spec["helpers"],witness=str(ROOT/"original.cjs"),state=str(state),binding=expected)
        guard["send"](client,dict(config=channel,output=str(sink),binding=context))
        if name!="wrong-creation":
            guard["receive"](frames,"LAYOUT_STAGED")
            if name=="changed-registry":
                original.write_bytes(original.read_bytes()+b"\n")
            guard["send"](client,dict(command="CONTINUE"))
        if name=="success":
            result=guard["receive"](frames,"PLANE_VERIFIED")
            plane=sink/"centered-a-float64.integration.f32le"
            require(sha(plane.read_bytes())==result["sha256"] and plane.stat().st_size==16384
                    and client.wait(timeout=15)==0,"verified file from real original")
        else:
            refusal=guard["receive"](frames,"AUTHORITY_REFUSED")
            require(("ancestry" if name=="wrong-creation" else "registry bytes") in refusal["reason"] and
                    not list(sink.glob("*.integration.f32le")) and client.wait(timeout=15)==37,
                    "authority refusal before plane creation")
        guard["send"](guardian,dict(command="RELEASE"))
        end=state/(lease+"-released.json")
        if name=="success":
            guard["receive"](recv,"LEASE_RELEASED")
            require(end.is_file() and not active.exists() and guardian.wait(timeout=15)==0,"isolated release")
        else:
            failure=guard["receive"](recv,"ISOLATED_REFUSAL")
            require(failure["reason"]=="PARENT_FAILED_RESERVATION_RETAINED" and
                    active.read_bytes()==active_raw and not end.exists() and guardian.wait(timeout=15)==3,
                    "failed reservation retained")
        return dict(planeWritten=name=="success",released=name=="success",retained=name!="success")
    finally:
        for item in (client,guardian):
            guard["cleanup"](item)


def main():
    out=Path(sys.argv[1]).resolve()
    require(out.parent==ROOT and out.name in ("prova","replay"),"isolated test location")
    raw=(ROOT/"protocollo.json").read_bytes()
    spec=json.loads(raw)
    g=ROOT/"guardian.py"
    source=g.read_bytes()
    require(sha(source)==spec["guardianHarnessPin"],"guardian harness")
    ns={"__name__":"harness", "__file__":str(g)}
    exec(compile(source,str(g),"exec"),ns)
    results={name:run(out,name,ns,spec) for name in spec["scenarios"]}
    report=dict(schema="BKL046_DRIZZLE_PIPE_LIVE_ISOLATED_AUTHORITY_V1",protocolSha256=sha(raw),results=results,
                actualWindowsProcesses=True,canonicalRegistryAccessed=False,nativeExecutions=0,
                scientificClosures=0,admissionRequested=False)
    with (out/"riepilogo.json").open("x",encoding="utf-8",newline="\n") as stream:
        stream.write(json.dumps(report,sort_keys=True,indent=2)+"\n")
    print(json.dumps(report,sort_keys=True))


if __name__=="__main__":
    main()
