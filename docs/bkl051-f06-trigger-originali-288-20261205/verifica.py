"""Join verified QHY trigger exports to fully hashed F06 XISF originals."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

ROOT = Path(__file__).parent.parent
TRIGGER = ROOT / "BKL051-F06-rilettura-trigger-288-20261205/verifica.py"
TRIGGER_PIN = "abab27e99499ca7e76da83b24685cfae5cde0bd6aec892b68153a209252935d2"
XISF = ROOT / "BKL051-F06-originali-XISF-288-20261205/verifica.py"
XISF_PIN = "caa2f83c14ca720d5d2a8eb21cb389ca02a86cb4b1ee8a919d131db31640804a"


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def load(path, pin):
    raw = path.read_bytes()
    need(digest(raw) == pin, "F06_TRIGGER_ORIGINAL_CODE_PIN")
    scope = {"__file__": str(path), "__name__": "f06_trigger_original_dependency"}
    exec(compile(raw, str(path), "exec"), scope)
    return scope


def join(trigger, associations):
    observed = {}
    for entry in associations:
        key = (entry["session"], entry["reviewOrder"])
        need(key not in observed, "F06_TRIGGER_ORIGINAL_REPEATED_SLOT")
        observed[key] = (entry["originalLeaf"], entry["sha256"])
    declared = {}
    for session in trigger["sessions"]:
        for frame in session["frames"]:
            key = (session["session"], frame["reviewOrder"])
            need(key not in declared, "F06_TRIGGER_ORIGINAL_REPEATED_SLOT")
            declared[key] = (frame["originalName"], frame["originalSha256"])
    need(len(observed) == len(declared) == 288 and observed == declared,
         "F06_TRIGGER_ORIGINAL_ASSOCIATION")
    rows = sorted((*slot, *image) for slot, image in observed.items())
    return digest(json.dumps(rows, separators=(",", ":"), ensure_ascii=True).encode())


def run(roster, plan, telemetry, trigger, policy, trials, export_one, export_two,
        originals, sources, *, config_pin, policy_pin, trials_pin, tolerance_us, rate_error_ppm):
    byte_paths = (roster, plan, telemetry, trigger, policy, trials, export_one, export_two)
    snapshot = tuple(path.read_bytes() for path in byte_paths)
    temporal = load(TRIGGER, TRIGGER_PIN)
    images = load(XISF, XISF_PIN)
    timing = temporal["run"]((roster, telemetry, trigger, policy, trials, export_one, export_two),
                             config_pin=config_pin, policy_pin=policy_pin, trials_pin=trials_pin,
                             tolerance_us=tolerance_us, rate_error_ppm=rate_error_ppm)
    xisf = images["run"](roster, plan, telemetry, originals, sources)
    need(xisf["checkedHeaders"] == xisf["checkedCompleteStreams"] == timing["calibratedTiming"]["checkedFrames"] == 288
         and xisf["rosterSha256"] == timing["calibratedTiming"]["clock"]["rosterSha256"] == digest(snapshot[0])
         and xisf["telemetrySha256"] == timing["calibratedTiming"]["clock"]["telemetrySha256"] == digest(snapshot[2])
         and xisf["planSha256"] == digest(snapshot[1])
         and timing["calibratedTiming"]["declaredTriggerSha256"] == digest(snapshot[3])
         and [row["recorderExportSha256"] for row in timing["sessions"]] == list(map(digest, snapshot[-2:])),
         "F06_TRIGGER_ORIGINAL_INPUT_JOIN")
    source_fingerprints = {row["sha256"] for row in xisf["sourceRecords"]}
    need(not source_fingerprints.intersection(map(digest, snapshot[-2:])), "F06_TRIGGER_ORIGINAL_SOURCE_ALIAS")
    associations = join(temporal["read_document"](snapshot[3]), xisf["associations"])
    need(tuple(path.read_bytes() for path in byte_paths) == snapshot, "F06_TRIGGER_ORIGINAL_INPUT_CHANGED")
    return {"schema": "BKL051_F06_TRIGGER_ORIGINALS_REVIEW_288_V1", "checkedXisfStreams": 288,
            "checkedRawTriggerEvents": 288, "associationsSha256": associations,
            "rosterSha256": digest(snapshot[0]), "planSha256": digest(snapshot[1]),
            "telemetrySha256": digest(snapshot[2]), "triggerSha256": digest(snapshot[3]),
            "recorderExports": timing["sessions"], "sourceRecords": xisf["sourceRecords"],
            "frameTreatment": timing["calibratedTiming"]["frameTreatment"],
            "productionQualified": False, "admissionRequested": False}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    names = ("roster", "plan", "telemetry", "trigger", "policy", "trials",
             "export_one", "export_two", "originals", "sources")
    for name in (*names, "output"):
        parser.add_argument(name, type=Path)
    for name in ("config-pin", "policy-pin", "trials-pin"):
        parser.add_argument(f"--{name}", required=True)
    for name in ("tolerance-us", "rate-error-ppm"):
        parser.add_argument(f"--{name}", required=True, type=int)
    args = vars(parser.parse_args())
    paths = [args.pop(name) for name in names]
    output = args.pop("output")
    result = run(*paths, **args)
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False), file=stream)
