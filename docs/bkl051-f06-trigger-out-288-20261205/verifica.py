"""Apply the calibrated QHY trigger bridge to the pinned F06 review roster."""
import hashlib
from pathlib import Path

ROOT = Path(__file__).parent.parent
TRIGGER = ROOT / "BKL051-F06-trigger-out-legame-temporale-20261204/lega-trigger.py"
TRIGGER_PIN = "2c1760a8d245a186c55d57a09dca1268a1b7632180350096a185ebfa91125bc9"
CLOCK = ROOT / "BKL051-F06-provenienza-temporale-288-20261205/verifica.py"
CLOCK_PIN = "7687147c23d69514464f1e890612ccc7ac6d93592cf0f1d9c6c42fffcf1b25bb"
REVIEW_ROSTER = "19de610a4a0ce8e9e785bf09089d729a62102e01b19f7b4381fc18451f688fbb"


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def replace(text, pairs):
    for old,new in pairs:
        require(text.count(old)==1,f"REVIEW_SOURCE_ANCHOR:{old[:36]}")
        text=text.replace(old,new)
    return text


def load(path,pin):
    raw=path.read_bytes()
    require(hashlib.sha256(raw).hexdigest()==pin,"REVIEW_CODE_PIN")
    return raw.decode("utf-8").replace("\r\n","\n")


def build():
    raw=load(TRIGGER,TRIGGER_PIN)
    updated=replace(raw,(
        ('ROSTER_PIN = "2aef6057de3920919efb55b785129359dfd6518a5b7473417cb9f76959cfa877"',
         f'ROSTER_PIN = "{REVIEW_ROSTER}"'),
        ('len(rows) == 240','len(rows) == 288'),
        ('== 120,\n                "F06_TRIGGER_BRIDGE_FRAME_COUNT"','== 144,\n                "F06_TRIGGER_BRIDGE_FRAME_COUNT"'),
        ('raw["blockSequence"] == int(slot["blockSequence"]) and',
         '''type(raw["reviewOrder"]) is int and raw["reviewOrder"] == int(slot["reviewOrder"]) and
                    raw["slotOrigin"] == slot["slotOrigin"] and
                    raw["canonicalBlockSequence"] == (int(slot["blockSequence"]) if slot["blockSequence"] else None) and'''),
        ('"schema": "BKL051_F06_DECLARED_PHYSICAL_EDGE_EVIDENCE_V1",',
         '"schema": "BKL051_F06_DECLARED_PHYSICAL_EDGE_EVIDENCE_REVIEW_288_V1", "rosterSha256": ROSTER_PIN,'),
        ('edge["validate"](roster_raw, telemetry_raw, packet_bytes(outcome),',
         'validate_calibrated(edge, roster_raw, telemetry_raw, packet_bytes(outcome),'),
        ('"checkedFrames": result["checkedFrames"]','"checkedFrames": sum(s["checkedFrames"] for s in result["sessions"])'),
        ('BKL051_F06_CALIBRATED_TRIGGER_BRIDGE_LAB_V1','BKL051_F06_CALIBRATED_TRIGGER_BRIDGE_REVIEW_288_V1'),
    ))
    def calibrated(edge, *inputs, expected_source, **kwargs):
        raw_clock=load(CLOCK,CLOCK_PIN)
        scope={"__file__":str(CLOCK),"__name__":"review_calibrated_clock"}
        exec(compile(raw_clock,str(CLOCK),"exec"),scope)

        def clock(record):
            return edge["Clock"](record, expected_source=expected_source)

        scope["read_clock"]=lambda path:{**edge,"Clock":clock}
        return scope["validate"](CLOCK,*inputs,**kwargs)

    scope={"__file__":str(TRIGGER),"__name__":"review_trigger","validate_calibrated":calibrated}
    exec(compile(updated,str(TRIGGER),"exec"),scope)
    return scope

if __name__=="__main__":
    import argparse
    import json

    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("roster","telemetry","trigger","policy","trials","output"):
        parser.add_argument(name,type=Path)
    parser.add_argument("--policy-pin",required=True)
    parser.add_argument("--trials-pin",required=True)
    parser.add_argument("--tolerance-us",required=True,type=int)
    parser.add_argument("--rate-error-ppm",required=True,type=int)
    args=parser.parse_args()
    facts=build()["validate"](ROOT,*(p.read_bytes() for p in (args.roster,args.telemetry,args.trigger,args.policy,args.trials)),
                              policy_pin=args.policy_pin,trials_pin=args.trials_pin,
                              tolerance_us=args.tolerance_us,rate_error_ppm=args.rate_error_ppm)
    with args.output.open("x",encoding="utf-8",newline="\n") as out:
        print(json.dumps(facts,indent=2,sort_keys=True,allow_nan=False),file=out)
