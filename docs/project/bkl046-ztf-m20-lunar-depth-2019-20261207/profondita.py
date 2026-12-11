"""Replay the metadata limiting-magnitude decomposition from pinned public ZTF logs."""
import csv
from hashlib import sha256
from io import StringIO
import json
from math import log10
from pathlib import Path
import re
from statistics import median
import sys

source = Path(sys.argv[1])
pins = dict(
    **{"acquisizione.json": "61f6a5032f5f8fc9d1b9f8dab9a5609f338d215f15e01e9aaa0051d3a0ad3474",
       "recupero.json": "9a29af9937a54007c60b929195a10a91c3cd9ff0c9d11ecf3383e6d1a80e769d",
       "riscontro.json": "78dc6ecde5a485d9904efa90a66b874d98e01ca2d822451f91266acc6cf830c2",
       "piano.json": "b17bc3cb0065f186ae9099f1fa17032aa522844e46444cca43ab5c4d5407e210",
       "metadati-2019.csv": "146d2f31c18730edfb97d3a70c139b6edaaa9704339ba9229c16e88ce9fc6fc1"}
)
def read(name, expected):
    raw = (source / name).read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"{name}: wrong SHA256")
    return raw

def load(name):
    return json.loads(read(name,pins[name]))

def uniq(pattern, raw):
    matches = re.findall(pattern,raw)
    if len(matches) != 1:
        raise ValueError(f"Expected one occurrence of {pattern!r}")
    return matches[0]

index = {x["ref"]: x for x in load("acquisizione.json")}
for x in load("recupero.json"):
    old = index[x["ref"]]
    if not old.get("unavailable") or old["url"] != x["url"]:
        raise ValueError("Invalid acquisition recovery")
    index[x["ref"]] = x
metadata = {row["filefracday"]: row for row in csv.DictReader(
    StringIO(read("metadati-2019.csv",pins["metadati-2019.csv"]).decode("utf-8-sig")))}
plan = load("piano.json")["strict"]
earlier = load("riscontro.json")["report"]["strict"]["pairs"]
if len(plan) != len(earlier) or len(plan) != 5:
    raise ValueError("Unexpected comparison size")

def exposure(ref, prior_sky):
    entry = index[ref]
    stem = f"ztf_{ref}_000282_zr_c08_o_q1"
    raw = read("log/" + stem + "_sciimlog.txt",entry["sha256"])
    if f"/{stem}.fits".encode() not in raw or len(raw) != entry["bytes"]:
        raise ValueError(f"{ref}: wrong log")
    sky = float(uniq(rb"global image median of good pixels\s*=\s*([\d.]+)",raw))
    zp = float(uniq(rb"absolute photometric calibration zero point = ([\d.]+) mag",raw))
    inst, width, rms = map(float, uniq(
        rb"instrumental mag-limit from semi-empirical formula = ([-\d.]+) mag"
        rb" \(inputs: zp=0 mag, fwhm=([\d.]+) pix, snrlim=5, sigmapix=([\d.]+) DN",raw))
    meta = float(metadata[ref]["maglimit"])
    if sky != prior_sky or int(metadata[ref]["infobits"]) != 0:
        raise ValueError(f"{ref}: sky or flags changed")
    if abs(meta-zp-inst) > 0.00006:
        raise ValueError(f"{ref}: catalogue limit is inconsistent with log depth")
    return dict(ref=ref, skyDn=sky, zpMag=zp, instrumentalLimitMag=inst,
                fwhmPix=width, sigmaPixDn=rms, archiveLimitMag=meta,
                reconstructionResidualMag=meta-zp-inst)

pairs = []
for frozen, prior in zip(plan,earlier):
    if any(frozen[side]["ref"] != prior[side] for side in ("bright","dark")):
        raise ValueError("Frozen pair mismatch")
    a,b = [exposure(prior[side],prior[side+"Dn"]) for side in ("bright","dark")]
    # All deltas are Moon above minus Moon below.
    observed = a["archiveLimitMag"]-b["archiveLimitMag"]
    zeropoint = a["zpMag"]-b["zpMag"]
    noise = -2.5*log10(a["sigmaPixDn"]/b["sigmaPixDn"])
    width = -2.5*log10(a["fwhmPix"]/b["fwhmPix"])
    poisson = -1.25*log10(a["skyDn"]/b["skyDn"])
    pairs.append(dict(bright=a,dark=b, archiveDeltaMag=observed, zeropointDeltaMag=zeropoint,
                      measuredNoiseTermMag=noise, widthTermMag=width,
                      measuredNoiseModelResidualMag=observed-zeropoint-noise-width,
                      skyPoissonTermMag=poisson, skyPoissonModelResidualMag=observed-zeropoint-poisson-width))
summary = {k:median(row[k] for row in pairs) for k in pairs[0] if k not in ("bright","dark")}
summary["maxAbsoluteArchiveReconstructionResidualMag"] = max(
    abs(row[k]["reconstructionResidualMag"]) for row in pairs for k in ("bright","dark"))
for k in ("measuredNoiseModelResidualMag","skyPoissonModelResidualMag"):
    summary[k+"MedianAbsolute"] = median(abs(row[k]) for row in pairs)
print(json.dumps(dict(schema="BKL046_ZTF_M20_LUNAR_DEPTH_2019_V1",pins=pins,pairs=pairs,
                      summary=summary,nativeExecutions=0,scientificClosures=0),sort_keys=True,indent=2))

