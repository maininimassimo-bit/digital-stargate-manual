"""Measure registered control stars in F673N/F656N for all four MUSE visits."""
from hashlib import sha256
from itertools import combinations
import json
from math import expm1, log
from pathlib import Path
from statistics import median
import sys

SETUP = "f4632c170baeeaa8630a9fd9801db3583e216b9b11582fe5d8cda6ab01694054"
DECOMP = "c60a56cad256655bc33027e55b165975bcbaf4cf2db40ba11243c084bf54ebda"
MANIFEST = "ded02ac1e4616fbe29f3c2d39f0140cb1d160e248d507e6e5189fd3cbb604b74"
RED, MIDDLE = "F673N", "F656N"


def checked(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"Different pinned file: {path.name}")
    return raw


def main():
    archive, work, runtime, support, out = map(Path, sys.argv[1:])
    prior = archive/"BKL046-NGC1850-MUSE-finestre-coppia-20261203"
    original = prior/"verifica.py"
    source = checked(original, SETUP).decode()
    setup, boundary, _ = source.partition("replay_drift =")
    if not boundary:
        raise ValueError("Frozen setup boundary missing")
    sys.argv = [str(original), str(archive), str(prior), str(runtime), str(support)]
    ctx = {"__name__": "pinned_setup", "__file__": str(original)}
    exec(compile(setup, str(original), "exec"), ctx)
    model, base, bands, fits = (ctx[k] for k in ("model", "base", "bands", "fits"))
    decomposition = json.loads(checked(
        archive/"BKL046-NGC1850-MUSE-scomposizione-bande-20261204"/"riscontro.json", DECOMP))
    manifest = json.loads(checked(work/"acquisizione.json", MANIFEST))
    reference = decomposition["reference"]
    target_products = {row["product"] for row in decomposition["records"]} | {reference}
    mjd = {}
    for folder, observation in ctx["scopes"]:
        pid = observation["product"]
        if pid not in mjd:
            target_raw = checked(folder/observation["name"], observation["sha256"])
            from io import BytesIO
            mjd[pid] = float(fits.getheader(BytesIO(target_raw))["MJD-OBS"])
    cutouts = manifest["cutouts"]
    sample = sorted({c["sourceId"] for c in cutouts})
    if (len(sample) != 3 or len(cutouts) != 12 or
            {(c["product"], c["sourceId"]) for c in cutouts} !=
            {(p, sid) for p in target_products for sid in sample}):
        raise ValueError("Unexpected control cutout roster")

    fits_models = {}
    for cut in cutouts:
        file = work/cut["name"]
        raw = checked(file, cut["sha256"])
        if len(raw) != cut["bytes"]:
            raise ValueError("Cutout size mismatch")
        h = fits.getheader(BytesIO(raw))
        pid, sid = cut["product"], cut["sourceId"]
        if h["INSTRUME"] != "MUSE" or abs(float(h["MJD-OBS"])-mjd[pid]) > 1e-7:
            raise ValueError("Cutout epoch does not match the paired observation")

        def pinned(path, identity):
            if path != file or identity != sid:
                raise ValueError("Unexpected reader request")
            return raw

        trial = model["extract"]({**base, "pinned": pinned}, file, sid, cut["center"], bands)
        fits_models.setdefault(pid, {})[sid] = trial

    result = []
    for visit in decomposition["records"]:
        pid = visit["product"]
        for target in visit["models"]:
            key = target["model"]
            changes, unused = {}, []
            for sid in sample:
                new, old = fits_models[pid][sid][key], fits_models[reference][sid][key]
                if not new["eligible"] or not old["eligible"]:
                    unused.append(sid)
                    continue
                def color(item):
                    return item["filters"][RED]["counts"]/item["filters"][MIDDLE]["counts"]
                changes[sid] = log(color(new)/color(old))
            target_pair = target["full"]["logTerms"]["redMinusF656N"]
            controls = [a-b for a, b in combinations(changes.values(), 2)]
            span = max(map(abs, controls)) if controls else None
            result.append(dict(utc=visit["midUtc"], product=pid, model=key, targetPairLog=target_pair,
                controlLogChanges=changes, ineligibleControls=unused, controlPairLogDifferences=controls,
                targetPairExceedsAllControlGaps=(abs(target_pair) > span if span is not None else None),
                controlMedianPercent=(100*expm1(median(changes.values())) if changes else None)))
    if len(result) != 15:
        raise ValueError("Expected five models for each of three contrasts")
    summaries = []
    for row in decomposition["records"]:
        trials = [r for r in result if r["product"] == row["product"]]
        summaries.append(dict(utc=row["midUtc"], targetPct=[100*expm1(x["targetPairLog"]) for x in trials],
            maxControlGapPct=[max((100*expm1(abs(v)) for v in x["controlPairLogDifferences"]),default=None)
                              for x in trials],
            eligibleControls=[len(x["controlLogChanges"]) for x in trials],
            targetOutsideControlGap=sum(x["targetPairExceedsAllControlGaps"] is True for x in trials)))
    audit = dict(schema="BKL046_NGC1850_MUSE_CONTROL_F673_F656_V1", archiveManifestSha256=MANIFEST,
                  setupSha256=SETUP, decompositionSha256=DECOMP, reference=reference,
                  controls=sample, summaries=summaries, rows=result, extracted=fits_models,
                  brightnessMatched=False, independentSpectrum617=False,
                  scientificClosures=0, nativePixInsightRuns=0)
    with out.open("x", encoding="utf-8", newline="\n") as f:
        print(json.dumps(audit, sort_keys=True, indent=2, allow_nan=False), file=f)
    print(json.dumps(summaries))


if __name__ == "__main__":
    main()
