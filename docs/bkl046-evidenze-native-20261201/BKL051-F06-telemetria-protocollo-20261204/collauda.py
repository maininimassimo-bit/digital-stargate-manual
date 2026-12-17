from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import tempfile

here=Path(__file__).parent
validator=runpy.run_path(str(here/"verifica.py"))
root=Path(tempfile.mkdtemp(prefix="BKL051-F06-log-fixture-",dir="O:/"))
source=here.parent/"BKL051-F06-confondimento-ordine-pausa-20261204/riscontro.json"
design=json.loads(source.read_text())["prospectiveDesign"]
settings=dict(model="695A-M",gain=15,offset=132,binning=1,setpointC=-10,exposureToleranceMs=5)
plan=dict(durationsMs={"D1":1000,"D2":3000},gapsMs={"short":[3000,3500],"long":[19000,20000],
                                                   "connection":[15000,16000]},
          settings=settings,cameraIdentityAttestationSha256=sha256(b"fixture camera").hexdigest())
roster=validator["census"](plan,design)


def frame(number, time, duration, connection):
    name=f"synthetic-{number:03d}.xisf"
    raw=f"FIXTURE_NOT_CAMERA_ORIGINAL:{number}".encode()
    (root/name).write_bytes(raw)
    ms=plan["durationsMs"][duration]
    return dict(name=name,sha256=sha256(raw).hexdigest(),startMs=time,endMs=time+ms,
                exposureMs=ms,settings=settings,connectionId=connection)


sessions=[]
count=0
for session in (1,2):
    sequence=[]
    start=1000
    for name,row in roster.items():
        if row["session"]!=session:
            continue
        before,target=(row["priorDuration"],row["targetDuration"]) if "gap" in row else (row["duration"],)*2
        old=f"session-{session}-camera"
        new=old+"-reconnected" if row.get("arm")=="reconnect" else old
        count+=1
        prior=frame(count,start,before,old)
        pause=plan["gapsMs"][row.get("gap","connection")][0]+100
        cursor=prior["endMs"]+pause
        link=dict(connectMs=prior["endMs"]+500,readyMs=cursor-100) if old!=new else dict(connectMs=None,readyMs=None)
        frames=[]
        for _ in range(5):
            count+=1
            measured=frame(count,cursor,target,new)
            frames.append(measured)
            cursor=measured["endMs"]+5
        sequence.append(dict(id=name,prior=prior,connection=link,frames=frames))
        start=cursor+100
    sessions.append(dict(session=session,startUtc=f"2026-03-0{session}T19:00:00+00:00",
                         endUtc=f"2026-03-0{session}T20:00:00+00:00",
                         acquisitionLogSha256=sha256(f"fixture log {session}".encode()).hexdigest(),
                         cameraIdentityAttestationSha256=plan["cameraIdentityAttestationSha256"],
                         blocks=sequence))
inspect=validator["validate"]
passed=inspect(plan,sessions,design)
assert (passed["sessions"],passed["blocks"],passed["frames"])==(2,40,240)
validator["verify_files"](root,passed["files"])


def refuse(expected, mutate, custom=None):
    trial,trial_plan=deepcopy(sessions),deepcopy(plan)
    mutate(trial,trial_plan)
    try:
        if custom:
            custom(trial,trial_plan)
        else:
            inspect(trial_plan,trial,design)
    except ValueError as err:
        assert str(err)==expected,str(err)
    else:
        raise AssertionError(expected)


refuse("SESSION_BLOCK_ORDER",lambda x,p:x[0]["blocks"].pop())
refuse("TARGET_FRAME_COUNT",lambda x,p:x[0]["blocks"][0]["frames"].pop())
refuse("UNPLANNED_RECONNECT",lambda x,p:[v.update(connectionId="swapped") for v in x[0]["blocks"][0]["frames"]])
def wrong_gap(data,_):
    event=data[0]["blocks"][0]["frames"][0]
    event["startMs"]+=10000
    event["endMs"]+=10000
refuse("GAP_OUTSIDE_FROZEN_BAND",wrong_gap)
refuse("GAP_PLAN_OVERLAP",lambda x,p:p["gapsMs"].update(long=[3100,5000]))
refuse("SESSION_ATTESTATION",lambda x,p:x[1].update(cameraIdentityAttestationSha256="a"*64))
refuse("SESSION_LOG_PIN",lambda x,p:x[1].update(acquisitionLogSha256=x[0]["acquisitionLogSha256"]))
refuse("NONINDEPENDENT_TIME_WINDOWS",lambda x,p:x[1].update(startUtc=x[0]["startUtc"],endUtc=x[0]["endUtc"]))
refuse("ORIGINAL_NAME_REUSED",lambda x,p:x[0]["blocks"][0]["frames"][1].update(name=x[0]["blocks"][0]["frames"][0]["name"]))
refuse("FRAME_DURATION_OR_SETTINGS",lambda x,p:x[0]["blocks"][0]["frames"][0].update(exposureMs=20))
refuse("MONOTONIC_SESSION_WINDOW",lambda x,p:x[0].update(endUtc="2026-03-01T19:00:01+00:00"))
def check_files(data,p):
    available=inspect(p,data,design)
    validator["verify_files"](root,available["files"])
refuse("ORIGINAL_DIGEST_OR_IDENTITY",lambda x,p:x[0]["blocks"][0]["frames"][0].update(sha256="0"*64),check_files)

report={"schema":"BKL051_F06_CONTROLLED_FIRST_FRAME_INTAKE_TEST_V1","fixtureSessions":2,
        "fixtureBlocks":40,"fixtureFrameByteStreams":240,"refusals":12,"originalCameraFilesUsed":False,
        "productionQualified":False,"pixInsightStarted":False}
with Path(sys.argv[1]).open("x", encoding="utf-8",newline="\n") as f:
    json.dump(report,f,sort_keys=True,indent=2)
    f.write("\n")