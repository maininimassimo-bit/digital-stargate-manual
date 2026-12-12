"""Check an already admitted Orion frame and issue a stage/handle-bound ticket in memory."""
from hashlib import sha256
from pathlib import Path
import runpy
import sys
import tempfile
from uuid import UUID

ROOT=Path(__file__).parent.parent
STAGE_TOOL=ROOT/"BKL046-Orion-F658N-stage-candidata-R4-20261204/prepara.py"
R4_HELPER=ROOT/"DSG-Shared-BKL046-Drizzle-R4-evidence-0bf67a31294a/r4_drizzle.py"
STAGE=Path("O:/BKL046-Orion-F658N-stage-candidata-R4-20261204")
STAGE_PIN="9776e815276c0292a7ab7796d0a71200e7701985327db689b7f97f8036a9116c"
MARS="fe07f35f-ab77-430a-87b7-a529f2187768"
R4=Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1/state")


def need(ok,message):
    if not ok:
        raise ValueError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def module(path,pin):
    need(digest(path.read_bytes())==pin,"DEPENDENCY_PIN:"+path.name)
    return runpy.run_path(str(path))


def load():
    stage=module(STAGE_TOOL,"b9011b2a68b3c160e3b7190abce30a377adfe7fc1d88f0d1a61e3e337790395a")
    r4=module(R4_HELPER,"7d03d89cd0c2f3198f562a129cc230cb2a76e3191a8a6cff7fb44630eb057f3f")
    cfg=stage["load"]()
    need(stage["GATE_PIN"]==r4["R4_MANIFEST"] and stage["PIX_PIN"]==r4["PIXINSIGHT_SHA"],"INSTALLED_PIN_DISAGREEMENT")
    return stage,r4,cfg


def bind_frame(libs,records,frame,handle):
    stage,r4,cfg=libs
    _,dq,*_=cfg
    a,b,c=records
    active=r4["record"](a,dq["decode"],r4["ACTIVE_FIELDS"])
    owner=r4["record"](c,dq["decode"],{"pid","callerPid","creationFiletime"})
    need(type(b) is bytes and b==a,"TICKET_ACQUIRED_DIFFERS")
    reserve=active["reservation"]
    need(type(reserve) is str and reserve not in (r4["RETIRED"]|{MARS})
         and str(UUID(reserve))==reserve and UUID(reserve).version==4,"TICKET_RESERVATION_RETAINED_OR_INVALID")
    need(active["protocol"]=="DSG_PI_SERIAL_V1" and active["milestone"]=="BKL-046"
         and active["operation"]==stage["OPERATION"],"TICKET_FOREIGN_OPERATION")
    parent_pids={owner["pid"],owner["callerPid"],active["coordinatorPid"]}
    need(len(parent_pids)==3 and all(r4["pid"](pid) for pid in parent_pids)
         and type(owner["creationFiletime"]) is int and 0<owner["creationFiletime"]<2**64,"TICKET_PARENT")
    expect=dict(operation=stage["OPERATION"],reservation=reserve,manifestSha256=r4["R4_MANIFEST"],
                pid=owner["pid"],callerPid=owner["callerPid"],creationFiletime=str(owner["creationFiletime"]),
                activeSha256=digest(a),originalSha256=digest(c))
    need(type(frame) is dict and r4["canonical"](frame)==r4["canonical"](expect),"TICKET_FRAME")
    process=r4["handle"](handle,"ORIGINAL_HANDLE_RUNNING")
    session=handle.get("session")
    need(process["pid"] not in parent_pids and type(session) is int and 0<session<2**32
         and handle.get("originalHandleExitCode")==259 and handle.get("popenExitAfter") is None
         and handle.get("originalHandleExitFiletime")=="0","TICKET_RUNNING_PROCESS")
    need(r4["filetime"](active["startedUTC"])<=owner["creationFiletime"]<=r4["ticks"](process["creationFiletime"]),
         "TICKET_HANDLE_TIMELINE")
    return expect,dict(process,session=session)


def issue(libs, *, records,frame,handle,target,stage_pin,mode,released_raw):
    stage,_r4,cfg=libs
    need(mode in ("REPLICA","NATIVE_CAPTURE"),"TICKET_MODE")
    need(released_raw is None,"TICKET_ALREADY_RELEASED")
    expectation,process=bind_frame(libs,records,frame,handle)
    if mode=="NATIVE_CAPTURE":
        need(target==STAGE and stage_pin==STAGE_PIN,"TICKET_NATIVE_STAGE_PIN")
    else:
        need(target!=STAGE,"TICKET_REPLICA_ON_NATIVE_STAGE")
    mounted=stage["verify_candidate"](target,cfg,stage_pin)
    return {"schema":"BKL046_ORION_F658N_RUNTIME_TICKET_V1","mode":mode,
            "frame":expectation,"process":process,"stageRoot":target.as_posix(),
            "stageManifestSha256":stage_pin,"stagePlanSha256":mounted["planSha256"],
            "witnessRequiredBeforeScience":True,"admissionEstablishedByThisTool":False,"authorizesRelease":False}


def check(libs,ticket_raw,ticket_pin,**authority):
    _,_,cfg=libs
    _,dq,*_=cfg
    need(type(ticket_raw) is bytes and digest(ticket_raw)==ticket_pin,"TICKET_BYTES_PIN")
    packet=dq["decode"](ticket_raw)
    expected=issue(libs,**authority)
    need(type(packet) is dict and dq["encode"](packet)==dq["encode"](expected),"TICKET_SCOPE")
    return packet


def fixtures(libs,target,stage_pin):
    stage,r4,cfg=libs
    _,dq,*_=cfg
    started="2026-12-04T10:00:00+00:00"
    tick=r4["filetime"](started)
    parent=dict(pid=124,callerPid=125,creationFiletime=tick+10_000_000)
    origin=dq["encode"](parent)
    res="c8715644-b8ae-4d18-823d-317e01801971"
    a=dq["encode"](dict(protocol="DSG_PI_SERIAL_V1",milestone="BKL-046",operation=stage["OPERATION"],
                        reservation=res,coordinatorPid=123,startedUTC=started))
    frame=dict(operation=stage["OPERATION"],reservation=res,manifestSha256=r4["R4_MANIFEST"],
               pid=124,callerPid=125,creationFiletime=str(parent["creationFiletime"]),
               activeSha256=digest(a),originalSha256=digest(origin))
    handle=dict(schema=r4["HANDLE_SCHEMA"],state="ORIGINAL_HANDLE_RUNNING",sameOriginalPopenAndHandle=True,
                nativeProfileIdentityObserved=True,imageSha256=r4["PIXINSIGHT_SHA"],pid=126,session=2,
                creationFiletime=str(tick+30_000_000),originalHandleClosedByCollector=False,
                processSignalsSent=0,freshPidQueriesAfterPin=0,originalHandleExitCode=259,popenExitAfter=None,
                originalHandleExitFiletime="0")
    return dict(records=(a,a,origin),frame=frame,handle=handle,target=target,stage_pin=stage_pin,
                mode="REPLICA",released_raw=None)


def test(libs):
    stage,_,cfg=libs
    _,dq,*_=cfg
    observed=(R4/"active.json").read_bytes()
    actual_reserve=dq["decode"](observed)["reservation"]
    need(actual_reserve==MARS,"LIVE_RESERVATION_CHANGED")
    with tempfile.TemporaryDirectory(prefix="BKL046-Orion-ticket-replica-",dir=stage["OUTPUT"]) as directory:
        target=Path(directory)
        pin=stage["mount_candidate"](target,cfg)
        options=fixtures(libs,target,pin)
        raw=dq["encode"](issue(libs,**options))
        binding=digest(raw)
        checked=check(libs,raw,binding,**options)
        need(checked["process"]["session"]==2,"SESSION_BINDING")

        results={}
        def refusal(name,reason,function):
            try:
                function()
            except ValueError as exc:
                need(str(exc)==reason,name+":"+str(exc))
                results[name]=reason
            else:
                raise ValueError("ACCEPTED_INVALID:"+name)

        active,acquired,original=options["records"]
        refusal("actualRetainedMars","TICKET_RESERVATION_RETAINED_OR_INVALID",
                lambda:issue(libs,**dict(options,records=(observed,observed,original))))
        refusal("recordMismatch","TICKET_ACQUIRED_DIFFERS",
                lambda:issue(libs,**dict(options,records=(active,acquired+b" ",original))))
        refusal("alreadyReleased","TICKET_ALREADY_RELEASED",
                lambda:issue(libs,**dict(options,released_raw=b"fixture")))
        refusal("wrongFrame","TICKET_FRAME",lambda:issue(libs,**dict(options,frame=dict(options["frame"],callerPid=120))))
        refusal("replicaAsNative","TICKET_NATIVE_STAGE_PIN",lambda:issue(libs,**dict(options,mode="NATIVE_CAPTURE")))
        refusal("ticketChanged","TICKET_BYTES_PIN",lambda:check(libs,raw+b" ",binding,**options))
        refusal("differentProcess","TICKET_SCOPE",
                lambda:check(libs,raw,binding,**dict(options,handle=dict(options["handle"],pid=140))))
        refusal("differentSession","TICKET_SCOPE",
                lambda:check(libs,raw,binding,**dict(options,handle=dict(options["handle"],session=3))))
        refusal("differentFiletime","TICKET_SCOPE",lambda:check(libs,raw,binding,**dict(
            options,handle=dict(options["handle"],creationFiletime=str(int(options["handle"]["creationFiletime"])+1)))))
        asset=target/"science/phase-5-registered-quiet.xdrz"
        initial=asset.read_bytes()
        asset.write_bytes(initial+b" ")
        refusal("changedMountedAsset","FILE_PIN:"+asset.name,lambda:check(libs,raw,binding,**options))
        asset.write_bytes(initial)
        need(check(libs,raw,binding,**options)==checked and not (target/"ticket.json").exists(),"TICKET_READBACK")
    installed=stage["verify_candidate"](STAGE,cfg,STAGE_PIN)
    need((R4/"active.json").read_bytes()==observed,"LIVE_R4_CHANGED")
    return dict(schema="BKL046_ORION_F658N_STAGE_TICKET_TEST_V1",replicaRequired=True,rejections=results,
                nativeStageAssetsReadBack=installed["assetCount"],nativeStageManifestSha256=STAGE_PIN,
                terminalTicketPersisted=False,productionTicketIssued=False,admissionRequested=False,
                pixInsightStarted=False)


def main():
    report=Path(sys.argv[1])
    libs=load()
    result=test(libs)
    raw=libs[2][1]["encode"](result)
    with report.open("xb") as file:
        file.write(raw)
    print(raw.decode(),end="")


if __name__=="__main__":
    main()
