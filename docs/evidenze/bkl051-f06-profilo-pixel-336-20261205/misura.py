from argparse import ArgumentParser
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import re
import runpy
import sys


WEIGHTS = "BKL051-F06-pesi-contrasti-336-20261205/pesi.py"
WEIGHTS_PIN = "95d2a00d4e6d843ad9d2f87829c0d3a8a7304e79eb21a8b2bc8d6fa7fc382740"
PROFILE = "BKL051-F06-profilo-primo-frame-controllato-20261204/misura.py"
PROFILE_PIN = "8f951391ae0d026a402cf1983aa24e98debbbc369ab2293c0caedf723763ba37"
DIGEST = re.compile(r"[0-9a-f]{64}")
LEAF = re.compile(r"[A-Za-z0-9_-]+\.xisf", re.IGNORECASE | re.ASCII)


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(value):
    return sha256(value).hexdigest()


def read_pinned(path, pin):
    raw = path.read_bytes()
    need(bool(DIGEST.fullmatch(pin)) and digest(raw) == pin, "F06_PIXEL_PIN")
    return raw


def modules(root):
    for path, pin in ((root / WEIGHTS, WEIGHTS_PIN), (root / PROFILE, PROFILE_PIN)):
        read_pinned(path, pin)
    return runpy.run_path(str(root / WEIGHTS)), runpy.run_path(str(root / PROFILE))


def bind(assurance, telemetry_raw, roster, roster_pin, *, synthetic=False):
    needs = {
        "schema": "BKL051_F06_TRIGGER_PHYSICAL_LIMITS_REVIEW_336_V1",
        "checkedPhysicalDurations": 336,
        "checkedPhysicalPauses": 56,
        "checkedCalibrationOpticalDurations": 24,
    }
    need(all(assurance.get(key) == value for key, value in needs.items()), "F06_PIXEL_RECEIPT_SCHEMA")
    need(synthetic or not assurance.get("syntheticFixture", False), "F06_PIXEL_SYNTHETIC_RECEIPT")
    receipt = assurance["evidence"]
    need(receipt["checkedRawTriggerEvents"] == receipt["checkedXisfStreams"] == 336
         and receipt["rosterSha256"] == roster_pin
         and receipt["telemetrySha256"] == digest(telemetry_raw), "F06_PIXEL_RECEIPT_BINDING")
    sessions = json.loads(telemetry_raw)
    need([session["session"] for session in sessions] == [1,2], "F06_PIXEL_SESSIONS")
    proof, seen_leaves, seen_hashes, jobs = [], set(), set(), []
    for session in sessions:
        number = session["session"]
        slots = [slot for slot in roster if slot["session"] == str(number)]
        order = [slots[index]["blockId"] for index in range(0,168,6)]
        need(len(slots) == 168 and [block["id"] for block in session["blocks"]] == order,
             "F06_PIXEL_BLOCK_ORDER")
        for index, block in enumerate(session["blocks"]):
            frames = [block["prior"], *block["frames"]]
            need(len(frames) == 6, "F06_PIXEL_BLOCK_FRAMES")
            for offset, row in enumerate(frames):
                name, sha, header = row["name"], row["sha256"], row["headerSha256"]
                need(bool(LEAF.fullmatch(name)) and bool(DIGEST.fullmatch(sha))
                     and bool(DIGEST.fullmatch(header)) and name.casefold() not in seen_leaves
                     and sha not in seen_hashes, "F06_PIXEL_ORIGINAL_ASSOCIATION")
                seen_leaves.add(name.casefold())
                seen_hashes.add(sha)
                proof.append((number, index*6+offset+1, name, sha))
            slot = slots[index*6+1]
            jobs.append((number, index, block, slot))
    need(digest(json.dumps(sorted(proof),separators=(",",":"),ensure_ascii=True).encode())
         == receipt["associationsSha256"], "F06_PIXEL_ORIGINAL_ASSOCIATION")
    return jobs


def estimate(jobs, images, template, profile, source_measure, weight_tool, roster, selection, core, np):
    measurements = []
    connected = {1:{}, 2:{}}
    connection = {1:{}, 2:{}}
    payload_hashes = set()
    for number, index, block, slot in jobs:
        arrays, pins = zip(*(images(row) for row in block["frames"]), strict=True)
        need(all(pin not in payload_hashes for pin in pins) and len(set(pins)) == 5,
             "F06_PIXEL_PAYLOAD_REUSE")
        payload_hashes.update(pins)
        measured = profile["measure_block"](arrays, template, np, source_measure)
        amount = measured["firstMinusLaterMedian"]["matchedBiasProfileAmplitude"]
        gap = block["frames"][0]["startMs"] - block["prior"]["endMs"]
        if index < 24:
            connected[number][block["id"]] = amount
        else:
            key = (slot["connectionArm"], slot["durationLabel"])
            need(key not in connection[number], "F06_PIXEL_RECONNECT_CELL")
            connection[number][key] = amount, gap
        measurements.append({"session": number, "block": block["id"], "observedGapMs": gap,
                             "payloadSha256": list(pins), **measured})
    contrasts = []
    for number in (1,2):
        blocks = weight_tool["connected"](roster, number)
        need(set(connected[number]) == {block for block,_ in blocks}, "F06_PIXEL_CONTRAST_MEMBERSHIP")
        models = []
        for initial in (False,True):
            model = weight_tool["weigh"](blocks, initial, [], selection, core)
            terms = {}
            for key, term in model["terms"].items():
                need(term["estimable"], "F06_PIXEL_COMPLETE_MODEL_RANK")
                effect = sum(float(Fraction(weight))*connected[number][block]
                             for block,weight in term["weights"].items())
                terms[key] = {"estimate": effect, "variancePerUnitNoise": term["variancePerUnitNoise"]}
            models.append({"firstBlockIndicator": initial, "contrasts": terms,
                           "residualDf": model["residualDf"]})
        incomparable = []
        for duration in ("D1","D2"):
            a,b = (connection[number][(arm,duration)] for arm in ("reconnect","remain_connected"))
            incomparable.append({"duration": duration,"estimate": a[0]-b[0],
                                 "observedGapDifferenceMs": a[1]-b[1]})
        contrasts.append({"session": number, "connectedModels": models,
                          "reconnectionControls": incomparable})
    return {"blocks": measurements, "sessions": contrasts,
            "causalRuleQualified": False, "scientificClosure": False, "admissionRequested": False}


def main():
    parser = ArgumentParser()
    for name in ("project", "runtime", "receipts", "telemetry", "originals", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--receipt-sha256", required=True)
    args = parser.parse_args()
    sys.path.insert(0,str(args.runtime))
    import numpy as np

    receipt = read_pinned(args.receipts,args.receipt_sha256)
    telemetry = args.telemetry.read_bytes()
    weight_tool, profile = modules(args.project)
    roster, selection, core = weight_tool["load"](args.project)
    jobs = bind(json.loads(receipt),telemetry,roster,weight_tool["ROSTER_PIN"])
    pixel,historical = (profile["load"](name) for name in ("pixel","historical"))
    original = args.originals.resolve(strict=True)
    template = historical["get_bias_profile"](Path("NUL"))

    def read_image(row):
        target = original / row["name"]
        identity = pixel["metadata"](target.lstat())
        record = {"relative":row["name"], "fileSha256":row["sha256"], "headerSha256":row["headerSha256"]}
        return pixel["raw_pixels"](original, record, "DARK", identity, np)

    result = estimate(jobs,read_image,template,profile,historical["measure"],
                      weight_tool,roster,selection,core,np)
    need(receipt == args.receipts.read_bytes() and telemetry == args.telemetry.read_bytes(),
         "F06_PIXEL_INPUT_CHANGED")
    result.update(receiptSha256=args.receipt_sha256,telemetrySha256=digest(telemetry),
                  rosterSha256=weight_tool["ROSTER_PIN"],signatureAuthenticatedHere=False,
                  historicalTemplateSha256=digest(template.astype("<f8").tobytes()))
    encoded = json.dumps(result, indent=2, sort_keys=True, allow_nan=False)
    with args.output.open("x", encoding="utf-8", newline="\n") as out:
        print(encoded,file=out)


if __name__ == "__main__":
    main()
