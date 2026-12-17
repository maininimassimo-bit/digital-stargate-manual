"""Project Orion capture addresses from a single R4-bound geometry and DQ witness."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import runpy
import sys
from uuid import UUID

ROOT=Path(__file__).parent.parent
N11B=ROOT/"BKL046-N11B-Drizzle-adattatore-nativo-R4-20261204/adattatore.py"
EVAL=ROOT/"BKL046-Orion-F658N-valutatore-cattura-20261204/valuta.py"
OPERATION="BKL046_ORION_F658N_DRIZZLE_PHASE_PAIR_001"
MARS_RESERVATION="fe07f35f-ab77-430a-87b7-a529f2187768"
R4_MANIFEST="61d38f0160ba2650cea167e7e1a5fbe5af1d4b448ddc085f2f8845f36e7a4150"


def need(ok,message):
    if not ok:
        raise ValueError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def module(path,pin):
    need(digest(path.read_bytes())==pin,"DEPENDENCY_PIN:"+path.name)
    return runpy.run_path(str(path))


def load(runtime):
    base=module(N11B,"30562ab0fc7336fa2daee8eb952898a542f3f12044c7e8baa6fbb925df654084")
    evaluator=module(EVAL,"3311204406f05a92449a2dbb204ab1bddb51f7830794fbe825517b69fd04c11c")
    _,oracle=evaluator["setup"]()
    return base["load"](runtime),oracle


def project(case,scale_one,grid):
    need(scale_one["scale"]==1 and scale_one["matrixDirection"]==1
         and scale_one["phaseDetectorPixels"]==[0.,0.],"ORION_UNSUPPORTED_SCALE_ONE")
    values=scale_one["referenceCenterOutputIndex"]
    need(type(values) is list and len(values)==2
         and all(type(v) in (float,int) and 0<=v<33 and int(v)==v for v in values),"ORION_SCALE_ONE_CENTER")
    center=[int(v) for v in values]
    deltas=[a-b for a,b in zip(center,grid["center"],strict=True)]
    addresses=[]
    for arm in case["arms"]:
        logical=arm["pixels"]
        physical=[[x+deltas[0],y+deltas[1]] for x,y in logical]
        need(all(0<=x<33 and 0<=y<33 for x,y in physical),"ORION_SAMPLE_OUTSIDE_RASTER")
        addresses.append({"mode":arm["mode"],"label":arm["label"],
                          "sidecarSha256":arm["sidecarSha256"],"sourceSha256":arm["sourceSha256"],
                          "logical":logical,"physical":physical})
    return {"phase":case["phase"],"physicalOutputCenter":center,"physicalShape":[33,33],"arms":addresses}


def prepare(context,active_raw,acquired_raw,original_raw,frame,handle,witness_raw, *,
            witness_sha,observed_utc,mode):
    (r4,numeric,templates,np),oracle=context
    active=r4["record"](active_raw,numeric["decode"],r4["ACTIVE_FIELDS"])
    parent=r4["record"](original_raw,numeric["decode"],{"pid","callerPid","creationFiletime"})
    need(type(acquired_raw) is bytes and acquired_raw==active_raw,"ORION_R4_ACQUIRED_DIFFERS")
    need(active["protocol"]=="DSG_PI_SERIAL_V1" and active["operation"]==OPERATION
         and active["milestone"]=="BKL-046" and r4["R4_MANIFEST"]==R4_MANIFEST,"ORION_FOREIGN_ADMISSION")
    res=active["reservation"]
    need(type(res) is str and res not in (r4["RETIRED"]|{MARS_RESERVATION})
         and str(UUID(res))==res and UUID(res).version==4,"ORION_FOREIGN_RESERVATION")
    need(all(r4["pid"](v) for v in (parent["pid"],parent["callerPid"],active["coordinatorPid"]))
         and type(parent["creationFiletime"]) is int and 0<parent["creationFiletime"]<2**64,
         "ORION_R4_PARENT")
    expected={"operation":OPERATION,"reservation":res,"manifestSha256":R4_MANIFEST,
              "pid":parent["pid"],"callerPid":parent["callerPid"],"creationFiletime":str(parent["creationFiletime"]),
              "activeSha256":digest(active_raw),"originalSha256":digest(original_raw)}
    need(type(frame) is dict and r4["canonical"](frame)==r4["canonical"](expected),"ORION_R4_FRAME")
    proc=r4["handle"](handle,"ORIGINAL_HANDLE_RUNNING")
    session=handle.get("session")
    pids={parent["pid"],parent["callerPid"],active["coordinatorPid"],proc["pid"]}
    need(len(pids)==4 and type(session) is int and 0<session<2**32
         and handle.get("originalHandleExitCode")==259 and handle.get("popenExitAfter") is None
         and handle.get("originalHandleExitFiletime")=="0","ORION_HANDLE_SCOPE")
    need(r4["filetime"](active["startedUTC"])<=parent["creationFiletime"]
         <=r4["ticks"](proc["creationFiletime"])<=r4["filetime"](observed_utc),"ORION_WITNESS_TIME")
    need(type(witness_raw) is bytes and digest(witness_raw)==witness_sha,"ORION_WITNESS_PIN")
    w=numeric["decode"](witness_raw)
    need(type(w) is dict and set(w)=={"schema","mode","process","frame","geometry","dq","inputArchiveSha256","inputPlanSha256"}
         and w["schema"]=="BKL046_ORION_F658N_BOUND_GEOMETRY_DQ_V1"
         and mode in ("REPLICA","NATIVE_CAPTURE") and w["mode"]==mode
         and w["inputArchiveSha256"]==oracle["inputArchiveSha256"]
         and w["inputPlanSha256"]==oracle["inputPlanSha256"],"ORION_WITNESS_SCOPE")
    need(w["frame"]==expected and w["process"]==dict(proc,session=session),"ORION_WITNESS_IDENTITY")
    geometry=numeric["encode"](w["geometry"])
    dq=numeric["encode"](w["dq"])
    pins=(digest(geometry),digest(dq))
    assessed=numeric["assess"](geometry,dq,pins,templates,np)
    need(assessed["supportsDetectorCoordinateModel"],"ORION_DQ_ADDRESSING")
    pair=[project(case,assessed["geometry"][0],oracle["logicalGrid"]) for case in oracle["cases"]]
    result={"schema":"BKL046_ORION_F658N_CAPTURE_ADDRESS_PLAN_V1","mode":mode,
            "frame":expected,"process":dict(proc,session=session),"witnessSha256":witness_sha,
            "geometrySha256":pins[0],"dqSha256":pins[1],"addressing":assessed["addressing"],
            "observedUtc":observed_utc,"inputArchiveSha256":oracle["inputArchiveSha256"],
            "inputPlanSha256":oracle["inputPlanSha256"],"phases":pair,
            "authorizesAdmission":False,"authorizesRelease":False,"nativeProvenanceEstablishedByThisTool":False}
    return result


def self_test(context):
    (r4,n,t,np),oracle=context
    reserve="c8715644-b8ae-4d18-823d-317e01801971"
    observed="2026-12-04T10:00:04+00:00"
    started="2026-12-04T10:00:00+00:00"
    tick=r4["filetime"](started)
    parent={"pid":124,"callerPid":125,"creationFiletime":tick+10_000_000}
    active=n["encode"](dict(protocol="DSG_PI_SERIAL_V1",milestone="BKL-046",operation=OPERATION,
                           reservation=reserve,coordinatorPid=123,startedUTC=started))
    original=n["encode"](parent)
    frame=dict(operation=OPERATION,reservation=reserve,manifestSha256=R4_MANIFEST,pid=124,callerPid=125,
               creationFiletime=str(parent["creationFiletime"]),activeSha256=digest(active),originalSha256=digest(original))
    handle=dict(schema=r4["HANDLE_SCHEMA"],state="ORIGINAL_HANDLE_RUNNING",sameOriginalPopenAndHandle=True,
                nativeProfileIdentityObserved=True,imageSha256=r4["PIXINSIGHT_SHA"],pid=126,session=2,
                creationFiletime=str(tick+30_000_000),originalHandleClosedByCollector=False,processSignalsSent=0,
                freshPidQueriesAfterPin=0,originalHandleExitCode=259,popenExitAfter=None,originalHandleExitFiletime="0")

    def packet(shift,address="detector"):
        g,dq=n["mock"](t,np,[(0.,0.),(-.25,-.25)],[shift,(3,-1)],[1,1],[address]*2)
        return dict(schema="BKL046_ORION_F658N_BOUND_GEOMETRY_DQ_V1",mode="REPLICA",
                    process=dict(r4["handle"](handle,"ORIGINAL_HANDLE_RUNNING"),session=2),frame=frame,
                    geometry=n["decode"](g),dq=dq,
                    inputArchiveSha256=oracle["inputArchiveSha256"],inputPlanSha256=oracle["inputPlanSha256"])

    def invoke(w, *, cap=handle, adm=frame, acq=active, act=active, mode="REPLICA", witness_pin=None):
        raw=n["encode"](w)
        return prepare(context,act,acq,original,adm,cap,raw,
                       witness_sha=witness_pin or digest(raw),observed_utc=observed,mode=mode)

    a=invoke(packet((0,-1)))
    b=invoke(packet((2,1)))
    centers=[p["phases"][0]["physicalOutputCenter"] for p in (a,b)]
    need(centers==[[16,15],[18,17]],"ORION_ORIGIN_TEST")
    count=sum(len(arm["physical"]) for ph in a["phases"] for arm in ph["arms"])
    need(count==782,"ORION_SAMPLE_COUNT")
    for first,second in zip(a["phases"],b["phases"],strict=True):
        for left,right in zip(first["arms"],second["arms"],strict=True):
            need(left["logical"]==right["logical"] and
                 all(x1==x0+2 and y1==y0+2 for (x0,y0),(x1,y1) in zip(left["physical"],right["physical"],strict=True)),
                 "ORION_PROJECTION_TRANSLATION")

    bad=deepcopy(packet((0,-1)))
    bad["geometry"]["frames"][0]["values"][0]=.99
    old_active=n["encode"](dict(n["decode"](active),reservation=MARS_RESERVATION))
    cases={
        "sessionChanged":(lambda:invoke(packet((0,-1)),cap=dict(handle,session=3)),"ORION_WITNESS_IDENTITY"),
        "birthChanged":(lambda:invoke(packet((0,-1)),cap=dict(handle,creationFiletime=str(tick+30_000_001))),"ORION_WITNESS_IDENTITY"),
        "witnessAltered":(lambda:invoke(packet((0,-1)),witness_pin="a"*64),"ORION_WITNESS_PIN"),
        "foreignFrame":(lambda:invoke(packet((0,-1)),adm=dict(frame,reservation=MARS_RESERVATION)),"ORION_R4_FRAME"),
        "retainedMars":(lambda:invoke(packet((0,-1)),act=old_active,acq=old_active),"ORION_FOREIGN_RESERVATION"),
        "acquiredChanged":(lambda:invoke(packet((0,-1)),acq=active+b" "),"ORION_R4_ACQUIRED_DIFFERS"),
        "referenceDq":(lambda:invoke(packet((0,-1),"reference")),"ORION_DQ_ADDRESSING"),
        "unmatchedGeometry":(lambda:invoke(bad),"ORIGIN_NO_UNIQUE_MATCH"),
        "replicaAsNative":(lambda:invoke(packet((0,-1)),mode="NATIVE_CAPTURE"),"ORION_WITNESS_SCOPE"),
    }
    rejected={}
    for name,(evaluate,reason) in cases.items():
        try:
            evaluate()
        except ValueError as exc:
            need(str(exc)==reason,name+":"+str(exc))
            rejected[name]=reason
        else:
            raise ValueError("ACCEPTED_INVALID:"+name)

    return {"schema":"BKL046_ORION_F658N_WITNESS_BINDING_FIXTURES_V1","centers":centers,
            "samplesPerProjection":count,"rejections":rejected,"nativeExecutions":0,"admissionRequested":False}


def main():
    runtime,out=map(Path,sys.argv[1:])
    context=load(runtime)
    result=self_test(context)
    with out.open("xb") as file:
        file.write(context[0][1]["encode"](result))
    print(context[0][1]["encode"](result).decode(),end="")


if __name__=="__main__":
    main()
