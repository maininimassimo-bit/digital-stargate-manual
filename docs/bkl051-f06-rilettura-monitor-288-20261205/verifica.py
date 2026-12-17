"""Reconcile each F06 timing declaration to the original monitor export."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re

ROOT = Path(__file__).parent.parent
CHAIN = ROOT / "BKL051-F06-catena-acquisizione-288-20261205/verifica.py"
CHAIN_PIN = "f5e8566d3b900868bf9c9f20b1599337aad3bdc5a878ebc9d1550ff4097fc91f"
SCHEMA = "BKL051_F06_MONITOR_SESSION_EXPORT_REVIEW_V1"
FIELDS = ("reviewOrder","slotOrigin","canonicalBlockSequence","blockId","frame",
          "originalName","originalSha256","startMonitorBracket","endMonitorBracket")


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def exact(left,right):
    return json.dumps(left,sort_keys=True,allow_nan=False)==json.dumps(right,sort_keys=True,allow_nan=False)


def reconcile(timing, originals, *, parse, configuration_pin):
    need(re.fullmatch(r"[a-f0-9]{64}",configuration_pin) is not None, "F06_MONITOR_CONFIGURATION_PIN")
    need(len(originals)==len(timing["sessions"])==2 and [1,2]==[s["session"] for s in timing["sessions"]],
         "F06_MONITOR_SESSION_COUNT")
    seen=set()
    receipts=[]
    for declared,raw in zip(timing["sessions"],originals,strict=True):
        pin=digest(raw)
        need(pin==declared["monitorOriginalSha256"] and pin not in seen,"F06_MONITOR_SOURCE_PIN")
        seen.add(pin)
        original=parse(raw)
        need(original["schema"]==SCHEMA and exact(original["session"],declared["session"]),
             "F06_MONITOR_SOURCE_SESSION")
        need(original["monitorConfigurationSha256"]==configuration_pin,"F06_MONITOR_CONFIGURATION_PIN")
        for field in ("edgeSource","monitorFrequencyHz","clockAlignmentAttestationSha256"):
            need(exact(original[field],declared[field]),"F06_MONITOR_SESSION_METADATA")
        need(exact(original["anchors"],declared["anchors"]),"F06_MONITOR_ANCHOR_MISMATCH")
        need(len(original["frames"])==len(declared["frames"])==144,"F06_MONITOR_EVENT_COUNT")
        for recorded,event in zip(original["frames"],declared["frames"],strict=True):
            need(set(recorded)==set(FIELDS) and exact(recorded,{key:event[key] for key in FIELDS}),
                 "F06_MONITOR_EVENT_MISMATCH")
        receipts.append({"session":declared["session"],"monitorSha256":pin,"verifiedFramePairs":144,
                         "verifiedAnchors":len(original["anchors"])})
    return receipts


def run(roster,plan,telemetry,evidence,originals,sources,*,configuration_pin,tolerance_us,rate_error_ppm):
    raw=CHAIN.read_bytes()
    need(digest(raw)==CHAIN_PIN,"F06_MONITOR_CHAIN_PIN")
    chain={"__file__":str(CHAIN),"__name__":"pinned_f06_chain"}
    exec(compile(raw,str(CHAIN),"exec"),chain)
    edge=chain["load"](*chain["FILES"][1])
    parser=edge["read_clock"](chain["CLOCK"])["read_document"]
    timing_raw=evidence.read_bytes()
    timing=parser(timing_raw)
    paths=[sources / f"session-{session}-monitor.original" for session in (1,2)]
    captured=[p.read_bytes() for p in paths]
    checked=reconcile(timing,captured,parse=parser,configuration_pin=configuration_pin)
    report=chain["run"](roster,plan,telemetry,evidence,originals,sources,
                        tolerance_us=tolerance_us,rate_error_ppm=rate_error_ppm)
    need(report["evidenceSha256"]==digest(timing_raw) and [p.read_bytes() for p in paths]==captured,
         "F06_MONITOR_INPUT_CHANGED")
    need([r["monitorSha256"] for r in checked]==[r["sha256"] for r in report["monitorRecords"]],
         "F06_MONITOR_CHAIN_JOIN")
    return {"schema":"BKL051_F06_SOURCE_MONITOR_REVIEW_288_V1","sourceSessions":checked,
            "configurationSha256":configuration_pin,"chain":report,
            "sourceHardwareAuthenticated":False,"productionQualified":False,"admissionRequested":False}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("roster","plan","telemetry","evidence","originals","sources","output"):
        parser.add_argument(name,type=Path)
    parser.add_argument("--configuration-sha256",required=True)
    parser.add_argument("--tolerance-us",required=True,type=int)
    parser.add_argument("--rate-error-ppm",required=True,type=int)
    args=parser.parse_args()
    facts=run(args.roster,args.plan,args.telemetry,args.evidence,args.originals,args.sources,
              configuration_pin=args.configuration_sha256,tolerance_us=args.tolerance_us,rate_error_ppm=args.rate_error_ppm)
    with args.output.open("x",encoding="utf-8",newline="\n") as out:
        print(json.dumps(facts,indent=2,sort_keys=True,allow_nan=False),file=out)