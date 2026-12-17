"""Measure cross-visit differential PSF correction on three exact PSFS."""
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import tempfile
import sys


ROOT = Path(__file__).parent
PRIOR = Path("O:/BKL046-ZTF-Cigno-Coppie-PS1-Due-Visite-20261209")
SUPPLEMENT = Path("O:/BKL046-ZTF-Cigno-Recupero-PSF-20261209")
AUTHORITY = "40e6a2799e8fc0f6fd5cbef65da79fd0964fcae8ac65c7b6455ab2897fefb190"


def pinned(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def once(source, old, new):
    if source.count(old) != 1:
        raise ValueError(f"Frozen measurement boundary differs: {old.strip()}")
    return source.replace(old, new)


MEASURE = """
                measurements = []
                for visit in plan["visits"]:
                    donors = [r for r in plan["visits"] if r != visit]
                    shift = median(median(control_obs[r, ident][1] - control_obs[r, ident][width]
                                          for r in donors) for ident in training)
                    if len(donors) != 2 or visit in donors:
                        raise ValueError("Invalid left-out visit")
                    isolated = []
                    for ident in held:
                        error = control_obs[visit, ident][width] - float(control[ident][1]) + anchor[visit]
                        isolated.append(dict(id=ident, common=error, withinVisit=error+delta[visit],
                                             transferred=error+shift))
                    crowded = []
                    for pair in width_fits:
                        rf, rb = pair["magnitudes"]
                        fit = pair_obs[visit, pair["faint"]][width]
                        f, b = fit["faintJointMag"], fit["brightJointMag"]
                        error = combined_mag(f, b) - combined_mag(rf, rb) + anchor[visit]
                        crowded.append(dict(id=pair["faint"], separationArcsec=pair["separation"],
                                             common=error, withinVisit=error+delta[visit], transferred=error+shift,
                                             contrast=(f-b)-(rf-rb)))
                    measurements.append(dict(target=visit, donors=donors, measuredDifferentialOffset=delta[visit],
                                             transferredDifferentialOffset=shift, commonZeroAnchor=anchor[visit],
                                             heldStars=isolated, pairs=crowded))
                transfers.append(dict(axis=axis_name, side=k, width=width, byVisit=measurements,
                                      trainingCount=len(training)))
"""


def summary(transfers, names, widths):
    groups = []
    for target in names:
        for width in widths:
            rows = [r for fold in transfers if fold["width"] == width for r in fold["byVisit"] if r["target"] == target]
            if len(rows) != 4:
                raise ValueError("Unexpected fold roster")
            endpoints = {}
            for key, fields in (("pairs", ("common","withinVisit","transferred","contrast")),
                                ("heldStars", ("common","withinVisit","transferred"))):
                endpoints[key] = dict(countPerFold=sorted({len(row[key]) for row in rows}),
                    medianOfFoldMedianAbsoluteResidual={field:median(median(abs(v[field]) for v in row[key]) for row in rows)
                                                        for field in fields})
            groups.append(dict(target=target,width=width,endpoints=endpoints))
    return groups


def main(args):
    assets, archive, reference, orion, runtime, output = args
    plan = json.loads(pinned(ROOT/"protocollo.json", AUTHORITY))
    parent = json.loads(pinned(PRIOR/"protocollo.json", plan["priorPlan"]))
    prior_report = json.loads(pinned(PRIOR/"riscontro.json",plan["priorReceipt"]))
    supplement = json.loads(pinned(SUPPLEMENT/"riscontro.json",plan["newPsfReceipt"]))
    old_visits = parent["visits"]
    new = plan["testedVisits"]
    if new != [*old_visits,"20180814427847"] or new != supplement["verifiedCentralPsfVisits"]:
        raise ValueError("Exact source visit roster differs")
    extra = supplement["products"][new[-1]]
    check = extra["sha256"]
    if check != plan["newPsfSha256"] or extra["shape"] != [23,23]:
        raise ValueError("August PSF source differs")
    extra = dict(extra, leaf=str((SUPPLEMENT/extra["leaf"]).resolve(strict=True)))
    pinned(Path(extra["leaf"]),check)
    parent = dict(parent, schema=plan["schema"], visits=new)
    prior_ids = {row["faint"] for fold in prior_report["folds"] for arm in fold["arms"] for row in arm["pairResults"]}
    engine = PRIOR/"misura.py"
    source = pinned(engine,plan["fitSource"]).decode()
    source = once(source, '    plan = json.loads(pinned(root / "protocollo.json", authority))',
                  "    plan = frozen_plan")
    source = once(source, 'if report["verifiedInputVisits"] != plan["visits"]',
                  'if report["verifiedInputVisits"] != former_visits')
    source = once(source, '    records = {(row["referenceId"], row["role"]): row for row in manifest["inputs"]}',
                  '    products[(plan["visits"][-1], "sciimgdaopsfcent.fits")] = verified_extra\n'
                  '    records = {(row["referenceId"], row["role"]): row for row in manifest["inputs"]}')
    source = once(source, "    folds = []\n", "    folds = []\n    transfers = []\n")
    anchor = "                arms.append(dict(width=width, offsets=delta, pairResults=values))"
    source = once(source, anchor, anchor + "\n" + MEASURE)
    source = once(source, '    with output.open("x", encoding="utf-8", newline="\\n") as writer:',
                 "    verified_run['transfers'] = transfers\n"
                 '    with output.open("x", encoding="utf-8", newline="\\n") as writer:')
    data = {}
    scope = dict(__file__=str(engine), __name__="cygnus_three_exact_visits", frozen_plan=parent,
                 former_visits=old_visits, verified_extra=extra, verified_run=data)
    exec(compile(source,str(engine),"exec"),scope)
    with tempfile.TemporaryDirectory(prefix="bkl046-cygnus-three-visits-") as directory:
        raw = Path(directory)/"engine-run.json"
        scope["main"](assets,archive,reference,orion,runtime,raw)
        summary_engine = json.loads(raw.read_bytes())
    transfer = data["transfers"]
    if len(transfer) != 12 or not (summary_engine["initialPairs"] == len(prior_ids) == 21):
        raise ValueError("Unexpected transfer scope")
    cohort = {x["id"] for fold in transfer for row in fold["byVisit"] for x in row["pairs"]}
    if not cohort or cohort-prior_ids or any({x["id"] for x in row["pairs"]} != cohort
                    for fold in transfer for row in fold["byVisit"]):
        raise ValueError("Common complete pair cohort differs by visit")
    result = dict(schema=plan["schema"], protocolSha256=AUTHORITY, visits=new, sourcePairs=len(prior_ids),
                  completePairCount=len(cohort), retainedIsolatedControls=summary_engine["controlStars"],
                  pairStatusCounts=summary_engine["pairStatusCounts"], threeVisitResults=summary(transfer,new,parent["widths"]),
                  transferMeasurements=transfer, fourthVisitTested=False, scientificClosures=0,nativeExecutions=0)
    with output.open("x",encoding="utf-8",newline="\n") as writer:
        json.dump(result,writer,sort_keys=True,indent=2,allow_nan=False)
        writer.write("\n")


if __name__ == "__main__":
    main(tuple(Path(arg) for arg in sys.argv[1:]))
