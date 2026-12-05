"""Join the exact review roster to its source records and raw XISF files."""
from collections import defaultdict
import csv
from datetime import datetime
import hashlib
from io import StringIO
import json
from pathlib import Path
import sys

ROOT = Path(__file__).parent.parent
ROSTER_PIN = "19de610a4a0ce8e9e785bf09089d729a62102e01b19f7b4381fc18451f688fbb"
BINDER_PIN = "eb54a2daa010ff78e3250e45b8cdc5ce0d7240bcb3d8530974871a123bb25668"
BRIDGE_PIN = "1b133f44afd2d62032549ac08095c01637939acf5d02753797b1b7f79bb9d4af"


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def load(path, pin):
    raw = path.read_bytes()
    need(digest(raw) == pin, "DEPENDENCY_PIN")
    namespace = {"__file__": str(path), "__name__": "f06_pinned_dependency"}
    exec(compile(raw, str(path), "exec"), namespace)
    return namespace


def join(roster, sessions, plan, intake):
    grouped = defaultdict(list)
    for slot in roster:
        grouped[int(slot["session"]), slot["blockId"]].append(slot)
    need([s["session"] for s in sessions] == [1,2], "REVIEW_SESSION_ORDER")
    durations, gaps, settings = (plan[key] for key in ("durationsMs","gapsMs","settings"))
    need(set(durations) == {"D1","D2"} and len(set(durations.values())) == 2 and
         all(intake["millis"](v)>0 for v in durations.values()), "REVIEW_DURATION_PLAN")
    need(set(gaps) == {"short","long","connection"} and all(
         len(pair)==2 and intake["millis"](pair[0])<intake["millis"](pair[1]) for pair in gaps.values()
    ) and gaps["short"][1]<gaps["long"][0], "REVIEW_PAUSE_PLAN")
    need(settings==dict(model="695A-M",gain=15,offset=132,binning=1,setpointC=-10,
                         exposureToleranceMs=settings["exposureToleranceMs"]) and
         intake["millis"](settings["exposureToleranceMs"])<=50, "REVIEW_SETTINGS")
    by_name, files, windows = {}, {}, []
    for session in sessions:
        label = session["session"]
        ids = [block for s,block in grouped if s==label]
        blocks = session["blocks"]
        need([b["id"] for b in blocks]==ids and len(ids)==24, "REVIEW_BLOCK_ORDER")
        start,end = map(intake["utc"], (session["startUtc"],session["endUtc"]))
        need(start<end and session["cameraIdentityAttestationSha256"]==plan["cameraIdentityAttestationSha256"],
             "REVIEW_SESSION_BINDING")
        windows.append((start,end))
        reference = datetime.fromisoformat(session["startUtc"].replace("Z","+00:00"))
        finish = -1
        for block in blocks:
            slots = grouped[label,block["id"]]
            frames = [block["prior"],*block["frames"]]
            need(len(slots)==len(frames)==6, "REVIEW_BLOCK_FRAME_COUNT")
            old, new = frames[0]["connectionId"], frames[1]["connectionId"]
            need(all(isinstance(x,str) and x for x in (old,new)), "CONNECTION_ID")
            for slot,item in zip(slots,frames,strict=True):
                begin,end = intake["frame"](item,durations[slot["durationLabel"]],settings,files)
                need(begin>finish, "REVIEW_FRAME_OVERLAP")
                if slot["frame"]=="1":
                    pause = slot["gapLabel"] or "connection"
                    lo,hi = gaps[pause]
                    need(lo<=begin-finish<=hi, "REVIEW_GAP_OUTSIDE_BAND")
                    link = block["connection"]
                    if slot["connectionArm"]=="reconnect":
                        reconnect,ready = map(intake["millis"], (link["connectMs"],link["readyMs"]))
                        need(old!=new and finish<reconnect<=ready<=begin,"REVIEW_RECONNECT")
                    else:
                        need(old==new and link=={"connectMs":None,"readyMs":None},"REVIEW_UNPLANNED_RECONNECT")
                need(slot["frame"]=="0" or item["connectionId"]==new,"REVIEW_CONNECTION_CONTINUITY")
                by_name[item["name"]] = (slot,reference,item)
                finish = end
        need(finish<=round((windows[-1][1]-start)*1000),"REVIEW_SESSION_WINDOW")
    need(windows[0][1]<=windows[1][0] or windows[1][1]<=windows[0][0],"REVIEW_SESSION_OVERLAP")
    need(len(by_name)==288 and len({pin for name,pin in files.values()})==288,"REVIEW_ORIGINAL_SCOPE")
    return by_name


def run(roster_path, plan_path, telemetry_path, originals, source_dir):
    raw, plan_raw, telemetry_raw = (p.read_bytes() for p in (roster_path,plan_path,telemetry_path))
    need(digest(raw)==ROSTER_PIN, "REVIEW_ROSTER_PIN")
    roster = list(csv.DictReader(StringIO(raw.decode("utf-8"))))
    plan, sessions = map(json.loads,(plan_raw,telemetry_raw))
    binder = load(ROOT/"BKL051-F06-catena-originali-acquisizione-20261204/lega-originali.py",BINDER_PIN)
    bridge = load(ROOT/"BKL051-F06-telemetria-header-XISF-20261204/incrocia.py",BRIDGE_PIN)
    intake = bridge["module"](bridge["INTAKE"],bridge["INTAKE_PIN"])
    reader = bridge["module"](bridge["READER"],bridge["HEADER_PIN"])["header"]
    records = join(roster,sessions,plan,intake)
    sources = binder["bind_sources"](plan,sessions,source_dir)
    tolerance = intake["millis"](plan["headerTimeToleranceMs"])
    need(tolerance<=1000, "REVIEW_HEADER_TOLERANCE")
    root = originals.resolve(strict=True)
    observed = {}
    for name,(slot,clock,frame) in records.items():
        observed[name] = bridge["crosscheck"](root,frame,clock,tolerance,reader)
    need(len({row[0] for row in observed.values()})==288, "REVIEW_HEADER_REUSE")
    intake["verify_files"](root,{name:frame["sha256"] for name,(_,_,frame) in records.items()})
    need(all(bridge["signature"]((root/name).lstat())==row[2] for name,row in observed.items()),"REVIEW_ORIGINAL_CHANGED")
    need(all(p.read_bytes()==original for p,original in
             ((roster_path,raw),(plan_path,plan_raw),(telemetry_path,telemetry_raw))) and
         sources==binder["bind_sources"](plan,sessions,source_dir), "REVIEW_INPUT_CHANGED")
    return {"schema":"BKL051_F06_REVIEW_288_XISF_BINDING_V1","rosterSha256":ROSTER_PIN,
            "planSha256":digest(plan_raw),"telemetrySha256":digest(telemetry_raw),"sourceRecords":sources,
            "checkedHeaders":len(observed),"checkedCompleteStreams":len(observed),
            "maxHeaderStartErrorMs":max(row[1] for row in observed.values()),
            "associations":[{"session":int(slot["session"]),"reviewOrder":int(slot["reviewOrder"]),
                             "expectedLeaf":slot["expectedLeaf"],"originalLeaf":name,
                             "sha256":frame["sha256"],"headerSha256":frame["headerSha256"]}
                            for name,(slot,_,frame) in records.items()],
            "externalAttestationsAuthenticated":False,"productionQualified":False,"admissionRequested":False}


if __name__=="__main__":
    *inputs,out = map(Path,sys.argv[1:])
    report=run(*inputs)
    with out.open("x", encoding="utf-8", newline="\n") as stream:
        print(json.dumps(report,indent=2,sort_keys=True,allow_nan=False),file=stream)