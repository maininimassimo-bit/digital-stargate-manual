"""Join the witnessed Orion projection to captured pixels and same-handle exit."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import runpy
import sys

ROOT=Path(__file__).parent.parent
WITNESS=ROOT/"BKL046-Orion-F658N-legame-testimone-R4-20261204/collega.py"
NUMERIC=ROOT/"BKL046-Orion-F658N-valutatore-cattura-20261204/valuta.py"
WITNESS_SHA="3007331a6c14d7e11205c79fa1d2ca06c16771e24a294add7d45c13cf15612a4"
NUMERIC_SHA="3311204406f05a92449a2dbb204ab1bddb51f7830794fbe825517b69fd04c11c"
SCHEMA="BKL046_ORION_F658N_PHYSICAL_CAPTURE_V1"


def need(ok,message):
    if not ok:
        raise ValueError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def module(path,pin):
    need(digest(path.read_bytes())==pin,"DEPENDENCY_PIN:"+path.name)
    return runpy.run_path(str(path))


def load(runtime):
    witness=module(WITNESS,WITNESS_SHA)
    numeric=module(NUMERIC,NUMERIC_SHA)
    shared,oracle=numeric["setup"]()
    context=witness["load"](runtime)
    need(context[1]==oracle,"ORACLE_CONTEXT_DIVERGENCE")
    return witness,numeric,shared,context


def numeric_from_physical(packet,projection,oracle,numeric,mode):
    need(type(packet) is dict and set(packet)=={
        "schema","mode","frame","process","projectionSha256","witnessSha256","captures"
    } and packet["schema"]==SCHEMA and packet["mode"]==mode==projection["mode"],"ORION_PHYSICAL_CAPTURE_SCOPE")
    need(packet["frame"]==projection["frame"] and packet["process"]==projection["process"],
         "ORION_PHYSICAL_CAPTURE_IDENTITY")
    need(packet["projectionSha256"]==digest(numeric["encode"](projection))
         and packet["witnessSha256"]==projection["witnessSha256"],"ORION_PHYSICAL_CAPTURE_BINDING")
    captures=packet["captures"]
    need(type(captures) is list and len(captures)==8,"ORION_PHYSICAL_CAPTURE_CENSUS")
    rows=[]
    for phase in projection["phases"]:
        for arm in phase["arms"]:
            observed=captures[len(rows)]
            need(type(observed) is dict and set(observed)=={
                "phase","mode","label","shape","physical","sidecarSha256","sourceSha256","values","weights"
            } and type(observed["phase"]) in (int,float) and observed["phase"]==phase["phase"]
                 and observed["mode"]==arm["mode"] and observed["label"]==arm["label"],"ORION_PHYSICAL_ARM")
            need(observed["shape"]==phase["physicalShape"] and all(type(v) is int for v in observed["shape"])
                 and observed["physical"]==arm["physical"]
                 and all(type(v) is int for row in observed["physical"] for v in row),"ORION_PHYSICAL_ADDRESSES")
            rows.append(dict(phase=phase["phase"],mode=arm["mode"],label=arm["label"],
                             sidecarSha256=observed["sidecarSha256"],sourceSha256=observed["sourceSha256"],
                             pixels=arm["logical"],values=observed["values"],weights=observed["weights"]))
    archive,plan,oracle_sha=numeric["identify"](oracle)
    return numeric["encode"](dict(schema=numeric["SCHEMA"],mode=mode,build=1719,inputArchiveSha256=archive,
                                  inputPlanSha256=plan,oracleSha256=oracle_sha,witnessSha256=projection["witnessSha256"],
                                  rejectionAddressing=projection["addressing"],logicalGrid=oracle["logicalGrid"],
                                  observations=rows))


def preclose(context, records, frame, running, witness_raw, capture_raw, *,
             witness_pin,capture_pin,observed_utc,mode):
    witness,numeric,shared,internal=context
    oracle=internal[1]
    projection=witness["prepare"](internal,*records,frame,running,witness_raw,witness_sha=witness_pin,
                                  observed_utc=observed_utc,mode=mode)
    need(type(capture_raw) is bytes and 0<len(capture_raw)<=1_000_000 and digest(capture_raw)==capture_pin,
         "ORION_PHYSICAL_CAPTURE_PIN")
    captured=shared["decode"](capture_raw)
    logical=numeric_from_physical(captured,projection,oracle,numeric,mode)
    comparison=numeric["evaluate"](logical,shared,oracle,mode,digest(logical),witness_pin)
    return {"schema":"BKL046_ORION_F658N_PRECLOSE_NUMERICAL_V1","mode":mode,
            "projectionSha256":digest(numeric["encode"](projection)),"frame":projection["frame"],
            "process":projection["process"],"witnessSha256":witness_pin,"captureSha256":capture_pin,
            "observedUtc":observed_utc,"comparison":comparison,
            "authorizesClose":False,"authorizesRelease":False}


def after_exit(context, pre, frozen_pre_pin, records, frame, running_at_capture, exited,
               witness_raw, capture_raw):
    _,numeric,_,internal=context
    r4=internal[0][0]
    need(digest(numeric["encode"](pre))==frozen_pre_pin,"ORION_PRECLOSE_PIN")
    need(digest(witness_raw)==pre["witnessSha256"] and digest(capture_raw)==pre["captureSha256"],
         "ORION_TERMINAL_PACKET_CHANGED")
    need(type(exited) is dict,"ORION_TERMINAL_HANDLE")
    process=r4["handle"](exited,"ORIGINAL_HANDLE_EXIT_OBSERVED")
    need(dict(process,session=exited.get("session"))==pre["process"]
         and type(exited.get("session")) is int,"ORION_TERMINAL_PROCESS_CHANGED")
    need(all(type(exited.get(key)) is int and exited[key]==0 for key in ("originalHandleExitCode","popenExitAfter"))
         and r4["ticks"](exited.get("originalHandleExitFiletime"))>=r4["filetime"](pre["observedUtc"]),
         "ORION_TERMINAL_EXIT_UNPROVEN")
    replay=preclose(context,records,frame,running_at_capture,witness_raw,capture_raw,
                    witness_pin=pre["witnessSha256"],capture_pin=pre["captureSha256"],
                    observed_utc=pre["observedUtc"],mode=pre["mode"])
    need(replay==pre,"ORION_TERMINAL_REPLAY_CHANGED")
    return {"schema":"BKL046_ORION_F658N_BOUND_NUMERICAL_EXIT_V1","mode":pre["mode"],
            "precloseSha256":frozen_pre_pin,"captureSha256":pre["captureSha256"],"originalHandleExitCode":0,
            "comparison":pre["comparison"],"nativeProvenanceEstablishedByThisTool":False,
            "normalCloseVerifiedByThisTool":False,"authorizesRelease":False,"scientificClosures":0}


def fixtures(context):
    witness,numeric,_,internal=context
    (r4,n,templates,np),oracle=internal
    op=witness["OPERATION"]
    reservation="c8715644-b8ae-4d18-823d-317e01801971"
    started="2026-12-04T10:00:00+00:00"
    observed="2026-12-04T10:00:04+00:00"
    tick=r4["filetime"](started)
    parent={"pid":124,"callerPid":125,"creationFiletime":tick+10_000_000}
    active=n["encode"](dict(protocol="DSG_PI_SERIAL_V1",milestone="BKL-046",operation=op,
                           reservation=reservation,coordinatorPid=123,startedUTC=started))
    original=n["encode"](parent)
    frame=dict(operation=op,reservation=reservation,manifestSha256=witness["R4_MANIFEST"],pid=124,callerPid=125,
               creationFiletime=str(parent["creationFiletime"]),activeSha256=digest(active),originalSha256=digest(original))
    running=dict(schema=r4["HANDLE_SCHEMA"],state="ORIGINAL_HANDLE_RUNNING",sameOriginalPopenAndHandle=True,
                 nativeProfileIdentityObserved=True,imageSha256=r4["PIXINSIGHT_SHA"],pid=126,session=2,
                 creationFiletime=str(tick+30_000_000),originalHandleClosedByCollector=False,processSignalsSent=0,
                 freshPidQueriesAfterPin=0,originalHandleExitCode=259,popenExitAfter=None,originalHandleExitFiletime="0")
    geometry,dq=n["mock"](templates,np,[(0.,0.),(-.25,-.25)],[(1,-1),(3,-1)],[1,1],["detector"]*2)
    witness_raw=n["encode"](dict(schema="BKL046_ORION_F658N_BOUND_GEOMETRY_DQ_V1",mode="REPLICA",
                                 process=dict(r4["handle"](running,"ORIGINAL_HANDLE_RUNNING"),session=2),frame=frame,
                                 geometry=n["decode"](geometry),dq=dq,
                                 inputArchiveSha256=oracle["inputArchiveSha256"],inputPlanSha256=oracle["inputPlanSha256"]))
    projection=witness["prepare"](internal,active,active,original,frame,running,witness_raw,
                                  witness_sha=digest(witness_raw),observed_utc=observed,mode="REPLICA")
    captures=[]
    for projected,expected in zip(projection["phases"],oracle["cases"],strict=True):
        for arm,values in zip(projected["arms"],expected["arms"],strict=True):
            captures.append(dict(phase=projected["phase"],mode=arm["mode"],label=arm["label"],
                                 shape=projected["physicalShape"],physical=arm["physical"],
                                 sidecarSha256=arm["sidecarSha256"],sourceSha256=arm["sourceSha256"],
                                 values=values["values"],weights=values["weights"]))
    capture=dict(schema=SCHEMA,mode="REPLICA",frame=frame,process=projection["process"],
                 projectionSha256=digest(numeric["encode"](projection)),witnessSha256=digest(witness_raw),captures=captures)
    exited=dict(running,state="ORIGINAL_HANDLE_EXIT_OBSERVED",originalHandleExitCode=0,popenExitAfter=0,
                originalHandleExitFiletime=str(tick+50_000_000))
    return (active,active,original),frame,running,exited,witness_raw,capture,observed


def self_test(context):
    _,numeric,_,_=context
    records,frame,running,exited,w,capture,observed=fixtures(context)
    raw=numeric["encode"](capture)

    def verify(data,mode="REPLICA"):
        body=numeric["encode"](data)
        return preclose(context,records,frame,running,w,body,witness_pin=digest(w),capture_pin=digest(body),
                        observed_utc=observed,mode=mode)

    pre=verify(capture)
    seal=digest(numeric["encode"](pre))

    def terminal(exit_=exited,body=raw,status=pre,r4_records=records):
        return after_exit(context,status,seal,r4_records,frame,running,exit_,w,body)

    result=terminal()
    negative={}
    def reject(name,expected,call):
        try:
            call()
        except ValueError as exc:
            need(str(exc)==expected,f"{name}:{exc}")
            negative[name]=expected
        else:
            raise ValueError("ACCEPTED_INVALID:"+name)

    variants=(
        ("physicalAddress",lambda p:p["captures"][0]["physical"].__setitem__(0,[3,3]),"ORION_PHYSICAL_ADDRESSES"),
        ("wrongPhase",lambda p:p["captures"][0].update(phase=.5),"ORION_PHYSICAL_ARM"),
        ("swappedStage",lambda p:p.update(projectionSha256="1"*64),"ORION_PHYSICAL_CAPTURE_BINDING"),
        ("wrongProcess",lambda p:p["process"].update(pid=132),"ORION_PHYSICAL_CAPTURE_IDENTITY"),
        ("sidecar",lambda p:p["captures"][0].update(sidecarSha256="0"*64),"CAPTURE_INPUT_BINDING"),
    )
    for name,change,reason in variants:
        value=deepcopy(capture)
        change(value)
        reject(name,reason,lambda:verify(value))
    reject("replicaAsNative","ORION_WITNESS_SCOPE",lambda:verify(capture,"NATIVE_CAPTURE"))
    reject("terminalReceipt","ORION_TERMINAL_PACKET_CHANGED",lambda:terminal(body=raw+b" "))
    reject("terminalProcess","ORION_TERMINAL_PROCESS_CHANGED",lambda:terminal(exit_=dict(exited,pid=132)))
    reject("terminalNonzero","ORION_TERMINAL_EXIT_UNPROVEN",
           lambda:terminal(exit_=dict(exited,originalHandleExitCode=1,popenExitAfter=1)))
    reject("terminalPremature","ORION_TERMINAL_EXIT_UNPROVEN",
           lambda:terminal(exit_=dict(exited,originalHandleExitFiletime=running["creationFiletime"])))
    reject("terminalRecords","ORION_R4_ACQUIRED_DIFFERS",
           lambda:terminal(r4_records=(records[0],records[1]+b" ",records[2])))
    reject("precloseAltered","ORION_PRECLOSE_PIN",lambda:terminal(status=dict(pre,observedUtc="2000-01-01T10:00:00Z")))
    return {"schema":"BKL046_ORION_F658N_BOUND_CAPTURE_EXIT_REPLICA_V1",
            "captures":len(capture["captures"]),"capturedPositions":sum(len(r["physical"]) for r in capture["captures"]),
            "terminal":result,"rejections":negative,"nativeExecutions":0,"admissionRequested":False}


def main():
    runtime,out=map(Path,sys.argv[1:])
    context=load(runtime)
    result=self_test(context)
    data=context[1]["encode"](result)
    with out.open("xb") as file:
        file.write(data)
    print(data.decode(),end="")


if __name__=="__main__":
    main()
