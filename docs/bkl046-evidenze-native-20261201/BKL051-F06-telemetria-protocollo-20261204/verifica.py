"""Check timing, control assignment and byte identity of the controlled F06 series."""
from datetime import datetime
from hashlib import file_digest,sha256
from pathlib import Path
import json
import re
import stat
import sys

DESIGN="e046eb411d3043e5d2ce1a5f615fbe6eff52e8d4eee00199ae06976555021333"
PIN=re.compile("[a-f0-9]{64}")
LEAF=re.compile("[A-Za-z0-9_][A-Za-z0-9_.-]*[.]xisf",re.IGNORECASE)


def need(ok,message):
    if not ok:
        raise ValueError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def millis(value):
    need(type(value) is int and value>=0,"MONOTONIC_TIME")
    return value


def utc(value):
    result=datetime.fromisoformat(value)
    need(result.tzinfo is not None,"UTC_TIMESTAMP_REQUIRED")
    return result.timestamp()


def verify_files(root, expected):
    identity_set=set()
    digest_set=set()
    for name,pin in expected.items():
        path=root/name
        before=path.lstat()
        need(stat.S_ISREG(before.st_mode) and not before.st_file_attributes&stat.FILE_ATTRIBUTE_REPARSE_POINT,
             "ORIGINAL_NOT_ORDINARY")
        key=(before.st_dev,before.st_ino)
        need(key not in identity_set and pin not in digest_set,"ORIGINAL_REUSED")
        identity_set.add(key)
        digest_set.add(pin)
        with path.open("rb") as stream:
            observed=file_digest(stream,"sha256").hexdigest()
        after=path.lstat()
        need((after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns)==
             (*key,before.st_size,before.st_mtime_ns) and observed==pin,
             "ORIGINAL_DIGEST_OR_IDENTITY")


def census(plan, design):
    durations=plan["durationsMs"]
    ranges=plan["gapsMs"]
    need(set(durations)=={"D1","D2"} and len(set(durations.values()))==2 and
         all(millis(value)>0 for value in durations.values()),"DURATION_PLAN")
    need(set(ranges)=={"short","long","connection"} and all(
         len(values)==2 and 0<=millis(values[0])<millis(values[1]) for values in ranges.values())
         and ranges["short"][1]<ranges["long"][0],"GAP_PLAN_OVERLAP")
    need(isinstance(plan["cameraIdentityAttestationSha256"],str) and
         PIN.fullmatch(plan["cameraIdentityAttestationSha256"]),"ATTESTATION_PIN")
    connected=[]
    for row in design["connectedBlocks"]:
        connected.append((f'{row["session"]}:connected:{row["block"]}:{row["position"]}',row))
    connection=[]
    for row in design["connectionControls"]:
        connection.append((f'{row["session"]}:connection:{row["duration"]}:{row["arm"]}',row))
    roster=dict(connected+connection)
    need(len(roster)==40,"DESIGN_ROSTER")
    return roster


def frame(raw, expected_duration, settings, files):
    name,pin=raw["name"],raw["sha256"]
    need(isinstance(name,str) and LEAF.fullmatch(name) and name.casefold() not in files,
         "ORIGINAL_NAME_REUSED")
    need(isinstance(pin,str) and PIN.fullmatch(pin),"ORIGINAL_PIN")
    start,end=millis(raw["startMs"]),millis(raw["endMs"])
    need(end>start and millis(raw["exposureMs"])==expected_duration and
         raw["settings"]==settings,"FRAME_DURATION_OR_SETTINGS")
    need(abs((end-start)-expected_duration)<=settings["exposureToleranceMs"],"FRAME_ELAPSED_DURATION")
    files[name.casefold()]=(name,pin)
    return start,end


def validate(plan,sessions,design):
    roster=census(plan,design)
    settings=plan["settings"]
    need(settings==dict(model="695A-M",gain=15,offset=132,binning=1,setpointC=-10,
                         exposureToleranceMs=settings["exposureToleranceMs"]) and
         type(settings["exposureToleranceMs"]) is int and 0<=settings["exposureToleranceMs"]<=50,
         "DETECTOR_SETTINGS")
    seen=set()
    files={}
    session_windows={}
    logs=set()
    per_session_blocks={}
    for session in sessions:
        label=session["session"]
        need(type(label) is int and label in (1,2) and label not in session_windows,"SESSION_ID")
        start,end=utc(session["startUtc"]),utc(session["endUtc"])
        need(end>start,"SESSION_WINDOW")
        session_windows[label]=(start,end)
        log=session["acquisitionLogSha256"]
        need(isinstance(log,str) and PIN.fullmatch(log) and log not in logs,"SESSION_LOG_PIN")
        logs.add(log)
        need(session["cameraIdentityAttestationSha256"]==plan["cameraIdentityAttestationSha256"],
             "SESSION_ATTESTATION")
        prior_end=-1
        ordered=list(session["blocks"])
        expected_order=[name for name, row in roster.items() if row["session"]==label]
        need([block["id"] for block in ordered]==expected_order,"SESSION_BLOCK_ORDER")
        for block in ordered:
            bid=block["id"]
            need(bid in roster and bid not in seen and roster[bid]["session"]==label,"BLOCK_ID")
            seen.add(bid)
            row=roster[bid]
            duration=plan["durationsMs"]
            previous,target=(row["priorDuration"],row["targetDuration"]) if "gap" in row else (row["duration"],)*2
            begin,finish=frame(block["prior"],duration[previous],settings,files)
            need(begin>prior_end,"BLOCK_OVERLAP")
            need(len(block["frames"])==5==row["framesAtTarget"],"TARGET_FRAME_COUNT")
            old=block["prior"]["connectionId"]
            new=block["frames"][0]["connectionId"]
            need(all(isinstance(x,str) and x for x in (old,new)),"CONNECTION_ID")
            link=block["connection"]
            reconnected=row.get("arm")=="reconnect"
            first_start=millis(block["frames"][0]["startMs"])
            if reconnected:
                connected,ready=millis(link["connectMs"]),millis(link["readyMs"])
                need(old!=new and finish<connected<=ready<=first_start,"CONNECTION_TRANSITION")
            else:
                need(old==new and link=={"connectMs":None,"readyMs":None},"UNPLANNED_RECONNECT")
            gap=first_start-finish
            low,high=plan["gapsMs"][row.get("gap","connection")]
            need(low<=gap<=high,"GAP_OUTSIDE_FROZEN_BAND")
            for item in block["frames"]:
                a,b=frame(item,duration[target],settings,files)
                need(a>finish and item["connectionId"]==new,"FRAME_SEQUENCE")
                finish=b
            prior_end=finish
        need(prior_end<=round((end-start)*1000),"MONOTONIC_SESSION_WINDOW")
        per_session_blocks[label]=len(ordered)
    need(seen==set(roster) and set(session_windows)=={1,2},"MISSING_BLOCK_OR_SESSION")
    w1,w2=session_windows[1],session_windows[2]
    need(w1[1]<=w2[0] or w2[1]<=w1[0],"NONINDEPENDENT_TIME_WINDOWS")
    return dict(blocks=len(seen),sessions=len(session_windows),frames=len(files),
                files={name:pin for name,pin in files.values()},
                perSessionBlocks=per_session_blocks)


def main():
    frozen,plan_file,telemetry,originals,out=map(Path,sys.argv[1:])
    raw=frozen.read_bytes()
    need(digest(raw)==DESIGN,"FROZEN_DESIGN_PIN")
    design=json.loads(raw)["prospectiveDesign"]
    plan=json.loads(plan_file.read_bytes())
    sessions=json.loads(telemetry.read_bytes())
    report=validate(plan,sessions,design)
    verify_files(originals,report.pop("files"))
    result=dict(schema="BKL051_F06_CONTROLLED_FIRST_FRAME_INTAKE_V1",**report,
                designSha256=DESIGN,planSha256=digest(plan_file.read_bytes()),
                telemetrySha256=digest(telemetry.read_bytes()),originalByteStreamsVerified=True,
                productionAttestationsVerifiedExternally=False,nativeExecutions=0,scientificClosures=0)
    with out.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(result,f,sort_keys=True,indent=2,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main()