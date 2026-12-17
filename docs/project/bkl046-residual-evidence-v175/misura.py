"""Run synthetic Drizzle capture under an actual process-bound isolated R4 reservation."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parent
BASE=Path("O:/")
REGISTRY=Path(r"K:\DigitalStarGate\pixinsight-coordination-20261114-r1")


def require(ok,detail):
    if not ok:
        raise ValueError(detail)


def sha(raw):
    return sha256(raw).hexdigest()


def checked(path,pin):
    data=path.read_bytes()
    require(sha(data)==pin,"fixed source bytes: "+path.name)
    return data


def verify_case(root, expected, context):
    terminal=json.loads((root/"terminal.json").read_bytes())
    require(terminal["context"]==context,"terminal must name original OS child")
    layout=json.loads((root/"layout.json").read_bytes())
    require(layout["context"]==context and sha(bytes.fromhex(layout["bytes"]))==layout["sha256"] and
            layout["bytes"]=="0000803f000000800000003e","layout identity")
    ids=set()
    count=0
    for file in sorted(root.glob("*.outputs.json")):
        row=json.loads(file.read_bytes())
        arm=row["id"]
        require(row["context"]==context and file.name==arm+".outputs.json" and
                set(row["snapshots"])=={"integration","weight"},"output receipt")
        intent=json.loads((root/(arm+".intent.json")).read_bytes())
        cleanup=json.loads((root/(arm+".cleanup.json")).read_bytes())
        require(intent["context"]==cleanup["context"]==context and intent["id"]==cleanup["id"]==arm
                and cleanup["state"]=="CAPTURED_VIEWS_CLOSED","paired intent and capture")
        require(arm not in ids,"one capture per arm")
        ids.add(arm)
        for role,info in row["snapshots"].items():
            leaf=arm+"."+role+".f32le"
            require(info["file"]==leaf and info["bytes"]==16384,"plane scope")
            raw=checked(root/leaf,info["sha256"])
            link=json.loads((root/(leaf+".layout-link.json")).read_bytes())
            require(len(raw)==16384 and link==dict(context=context,view=info["view"],leaf=leaf,
                    planeSha256=info["sha256"],layoutSha256=layout["sha256"]),"plane and layout link")
            count+=1
    require(len(ids)==terminal["completed"]==expected and count==2*expected,"completed arm count")
    return terminal,count


def run_one(mode,output,guard,spec):
    scenario="retained" if mode=="success" else "bad-plane"
    registry=output/mode
    registry.mkdir()
    files=output/("capture-"+mode)
    files.mkdir()
    guardian=child=None
    try:
        guardian=guard["start"]([ROOT/"guardian.py","--guardian",REGISTRY,registry])
        messages=guard["ready"](guardian.stdout)
        reserved=guard["receive"](messages,"LEASE_READY")["reservation"]
        active_path=registry/"active.json"
        active=active_path.read_bytes()
        child=subprocess.Popen(["node",str(ROOT/"figlio.cjs"),str(BASE),str(files),scenario],
                               stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,
                               creationflags=subprocess.CREATE_NO_WINDOW)
        creation=guard["born"](child)
        guard["send"](guardian,dict(command="BIND_ORIGINAL",pid=child.pid,creationFiletime=creation))
        bound=guard["receive"](messages,"ORIGINAL_BOUND")
        require(bound["pid"]==child.pid and bound["creationFiletime"]==creation,"bound actual Node process")
        original=json.loads((registry/(reserved+"-original.json")).read_bytes())
        require(original["pid"]==child.pid and str(original["creationFiletime"])==creation and
                original["callerPid"]==bound["callerPid"], "isolated original receipt")
        require(not (files/scenario).exists(),"no output before binding")
        context=dict(reservation=reserved,childPid=child.pid,childCreationFiletime=creation,
                     bindingSha256=spec["bindingSha256"],descriptorSha256=spec["mockDescriptorSha256"])
        stdout,stderr=child.communicate(json.dumps(context)+"\n",timeout=30)
        code=0 if mode=="success" else 37
        require(child.returncode==code,"test child exit: "+str((child.returncode,stdout[-300:],stderr[-1400:])))
        terminal,linked=verify_case(files/scenario,8 if code==0 else 1,context)
        require(active_path.read_bytes()==active and not (registry/(reserved+"-released.json")).exists(),
                "capture verified while isolated reservation held")
        guard["send"](guardian,dict(command="RELEASE"))
        if code:
            denied=guard["receive"](messages,"ISOLATED_REFUSAL")
            require(denied["reason"]=="PARENT_FAILED_RESERVATION_RETAINED" and guardian.wait(timeout=15)==3
                    and active_path.read_bytes()==active and not (registry/(reserved+"-released.json")).exists()
                    and terminal["viewsRemaining"]==2,"partial capture retained")
        else:
            guard["receive"](messages,"LEASE_RELEASED")
            released=json.loads((registry/(reserved+"-released.json")).read_bytes())
            require(released["reservation"]==context["reservation"] and released["parentExitCode"]==0
                    and not active_path.exists() and guardian.wait(timeout=15)==0
                    and terminal["viewsRemaining"]==0,"same reservation released")
        return dict(osOriginalWasNode=True,linkedPlanes=linked,exitCode=code,release=code==0,
                    retained=code!=0,terminal=terminal["state"])
    finally:
        for process in (child,guardian):
            guard["cleanup"](process)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    output=args.output.resolve()
    require(output.parent==ROOT and output.name in ("prova","replay"),"isolated test location")
    raw=(ROOT/"protocollo.json").read_bytes()
    cfg=json.loads(raw)
    guard={"__file__":str(ROOT/"guardian.py"),"__name__":"pinned_guardian_helpers"}
    checked(ROOT/"fixture-descriptor.json",cfg["mockDescriptorSha256"])
    g=checked(ROOT/"guardian.py",cfg["guardianHarnessSha256"])
    exec(compile(g,str(ROOT/"guardian.py"),"exec"),guard)
    checked(ROOT/"figlio.cjs",cfg["syntheticNodeChildSha256"])
    require(output.is_dir() and not any(output.iterdir()),"empty proof folder")
    results={case:run_one(case,output,guard,cfg) for case in ("success","failed-child")}
    obj=dict(schema="BKL046_DRIZZLE_OS_GUARDIAN_DISK_INTEGRATION_V1",protocolSha256=sha(raw),results=results,
             pixInsightStarted=False,canonicalRegistryAccessed=False,admissionRequested=False,
             nativeExecutions=0,scientificClosures=0,dataOrigin="synthetic")
    with (output/"riepilogo.json").open("x",encoding="utf-8",newline="\n") as stream:
        stream.write(json.dumps(obj,sort_keys=True,indent=2)+"\n")
    print(json.dumps(obj,sort_keys=True))


if __name__=="__main__":
    main()
