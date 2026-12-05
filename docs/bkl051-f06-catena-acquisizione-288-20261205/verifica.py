"""Join F06 review roster, source logs, XISF bytes and independent clock intervals."""
import argparse
import csv
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path

ROOT = Path(__file__).parent.parent
FILES = (
    ("BKL051-F06-originali-XISF-288-20261205/verifica.py",
     "caa2f83c14ca720d5d2a8eb21cb389ca02a86cb4b1ee8a919d131db31640804a"),
    ("BKL051-F06-provenienza-temporale-288-20261205/verifica.py",
     "7687147c23d69514464f1e890612ccc7ac6d93592cf0f1d9c6c42fffcf1b25bb"),
    ("BKL051-F06-catena-originali-acquisizione-20261204/lega-originali.py",
     "eb54a2daa010ff78e3250e45b8cdc5ce0d7240bcb3d8530974871a123bb25668"),
)
CLOCK = ROOT / "BKL051-F06-provenienza-temporale-posa-20261204/verifica-edge.py"


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def load(relative, expected):
    path = ROOT / relative
    raw = path.read_bytes()
    need(digest(raw) == expected, "F06_CHAIN_MODULE_PIN")
    scope = {"__file__": str(path), "__name__": "pinned_f06_dependency"}
    exec(compile(raw,str(path),"exec"),scope)
    return scope


def pause_check(roster, plan, sessions, timing, core):
    accepted = 0
    bounds = []
    for observer, witness in zip(sessions,timing["sessions"],strict=True):
        clock=core["Clock"](witness)
        slots=[slot for slot in roster if int(slot["session"])==observer["session"]]
        durations=plan["durationsMs"]
        b=plan["settings"]["exposureToleranceMs"]
        latest=None
        for slot,edge in zip(slots,witness["frames"],strict=True):
            start=clock.millis(clock.edge(edge["startMonitorBracket"]))
            end=clock.millis(clock.edge(edge["endMonitorBracket"]))
            duration=core["gap_between"](start,end)
            nominal=durations[slot["durationLabel"]]
            need(nominal-b<=duration[0]<=duration[1]<=nominal+b,
                 "F06_CHAIN_PHYSICAL_DURATION")
            if slot["frame"]=="1":
                lo,hi=plan["gapsMs"][slot["gapLabel"] or "connection"]
                band=core["gap_between"](latest,start)
                need(lo<=band[0]<=band[1]<=hi,"F06_CHAIN_PHYSICAL_PAUSE")
                bounds.append(band[1]-band[0])
                accepted+=1
            latest=end
    need(accepted==48,"F06_CHAIN_PAUSE_COUNT")
    return {"checkedPhysicalPauses":accepted,"maxPauseIntervalWidthMs":float(max(bounds))}


def run(roster_path,plan_path,telemetry_path,evidence_path,originals,sources,*,tolerance_us,rate_error_ppm):
    byte_paths=(roster_path,plan_path,telemetry_path,evidence_path)
    snapshot=tuple(p.read_bytes() for p in byte_paths)
    roster_raw,plan_raw,tel_raw,timing_raw=snapshot
    xim,edge,binder=(load(*item) for item in FILES)
    core=edge["read_clock"](CLOCK)
    plan,sessions,timing=map(core["read_document"],(plan_raw,tel_raw,timing_raw))
    checked=edge["validate"](CLOCK,roster_raw,tel_raw,timing_raw,tolerance_us=tolerance_us,rate_error_ppm=rate_error_ppm)
    roster=list(csv.DictReader(StringIO(roster_raw.decode("utf-8"))))
    paused=pause_check(roster,plan,sessions,timing,core)
    sources=sources.resolve(strict=True)
    def monitors():
        seen=set()
        return [binder["original_source"](sources,f"session-{entry['session']}-monitor.original",
                                          entry["monitorOriginalSha256"],seen) for entry in timing["sessions"]]
    before=monitors()
    images=xim["run"](roster_path,plan_path,telemetry_path,originals,sources)
    need(images["telemetrySha256"]==checked["telemetrySha256"]==digest(tel_raw) and
         images["planSha256"]==digest(plan_raw) and images["rosterSha256"]==checked["rosterSha256"]==digest(roster_raw)
         and images["checkedCompleteStreams"]==images["checkedHeaders"]==288
         and sum(s["checkedFrames"] for s in checked["sessions"])==288,"F06_CHAIN_INPUT_JOIN")
    need(tuple(p.read_bytes() for p in byte_paths)==snapshot and before==monitors(),"F06_CHAIN_INPUT_CHANGED")
    need(not ({row["sha256"] for row in images["sourceRecords"]} & {row["sha256"] for row in before}),
         "F06_CHAIN_SOURCE_ALIAS")
    return {"schema":"BKL051_F06_CHAIN_REVIEW_288_V1","rosterSha256":digest(roster_raw),
            "telemetrySha256":digest(tel_raw),"evidenceSha256":digest(timing_raw),"checkedXisf":288,
            "monitorRecords":before,"associationsSha256":digest(json.dumps(images["associations"],sort_keys=True,
            separators=(",",":")).encode()),**paused,"authenticatedExternalAttestations":False,
            "productionQualified":False,"admissionRequested":False}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("roster","plan","telemetry","evidence","originals","sources","output"):
        parser.add_argument(name,type=Path)
    parser.add_argument("--tolerance-us",required=True,type=int)
    parser.add_argument("--rate-error-ppm",required=True,type=int)
    args=parser.parse_args()
    report=run(args.roster,args.plan,args.telemetry,args.evidence,args.originals,args.sources,
               tolerance_us=args.tolerance_us,rate_error_ppm=args.rate_error_ppm)
    with args.output.open("x",encoding="utf-8",newline="\n") as out:
        print(json.dumps(report,indent=2,sort_keys=True,allow_nan=False),file=out)